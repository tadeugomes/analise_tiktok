import argparse
import concurrent.futures
import json
import os
import re
from pathlib import Path
from typing import Iterable, List, Optional, Set, Union
from urllib.parse import urlparse, quote
import requests
import pandas as pd

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]")

def safe_filename(name: str) -> str:
    return SAFE_FILENAME_RE.sub("_", name)

def basename_from_url(url: str) -> str:
    path = urlparse(url).path
    base = os.path.basename(path) or "file"
    return safe_filename(base)

def get_default_dataset_id(run_id: str, token: str) -> str:
    url = f"https://api.apify.com/v2/actor-runs/{run_id}"
    resp = requests.get(url, params={"token": token})
    resp.raise_for_status()
    data = resp.json().get("data") or resp.json()  # compat safeguard
    dsid = data.get("defaultDatasetId")
    if not dsid:
        raise RuntimeError("Run não possui defaultDatasetId.")
    return dsid

def iter_dataset_items(dataset_id: str, token: str, page_size: int = 1000) -> Iterable[dict]:
    offset = 0
    while True:
        params = {
            "clean": "true",
            "limit": page_size,
            "offset": offset,
            "token": token,
        }
        url = f"https://api.apify.com/v2/datasets/{dataset_id}/items"
        r = requests.get(url, params=params)
        r.raise_for_status()
        items: List[dict] = r.json() if r.headers.get("content-type","").startswith("application/json") else []
        if not items:
            break
        for it in items:
            yield it
        if len(items) < page_size:
            break
        offset += page_size

def iter_kv_store_keys(store_id: str, token: str, page_size: int = 1000) -> Iterable[dict]:
    exclusive = None
    sess = requests.Session()
    while True:
        params = {"limit": page_size}
        if token:
            params["token"] = token
        if exclusive:
            params["exclusiveStartKey"] = exclusive
        url = f"https://api.apify.com/v2/key-value-stores/{store_id}/keys"
        r = sess.get(url, params=params)
        r.raise_for_status()
        data = r.json()
        items = data.get("items", [])
        for it in items:
            yield it  # dict with at least 'key'; may include 'recordPublicUrl'
        exclusive = data.get("nextExclusiveStartKey")
        if not exclusive:
            break

def get_kv_download_url(store_id: str, item: dict, token: Optional[str]) -> str:
    url = item.get("recordPublicUrl")
    if url:
        if token and "token=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}token={token}"
        return url
    url = f"https://api.apify.com/v2/key-value-stores/{store_id}/records/{quote(item['key'])}"
    if token:
        url += f"?token={token}"
    return url

def get_kv_store_value(store_id: str, key: str, token: str) -> Optional[Union[dict, str]]:
    url = f"https://api.apify.com/v2/key-value-stores/{store_id}/records/{key}"
    params = {"token": token}
    r = requests.get(url, params=params)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    ctype = r.headers.get("content-type","")
    if ctype.startswith("application/json"):
        return r.json()
    else:
        return r.text

def extract_video_urls_from_item(item: dict) -> List[str]:
    # Extract video URLs from videoMeta keys, supporting both 'downloadAdd' and 'downloadAddr'
    urls = []
    vm = item.get("videoMeta") or {}
    for key in ("downloadAdd", "downloadAddr"):
        val = vm.get(key)
        if val is None:
            continue
        if isinstance(val, list):
            urls.extend([u for u in val if u])
        elif isinstance(val, str):
            if val:
                urls.append(val)
    # Also check if item itself has nested keys that are dicts with videoMeta keys (flattened)
    # For robustness, scan all dict values for videoMeta keys
    for v in item.values():
        if isinstance(v, dict):
            vm2 = v.get("videoMeta") or {}
            for key in ("downloadAdd", "downloadAddr"):
                val = vm2.get(key)
                if val is None:
                    continue
                if isinstance(val, list):
                    urls.extend([u for u in val if u])
                elif isinstance(val, str):
                    if val:
                        urls.append(val)
    for k in ("videoMeta.downloadAddr", "videoMeta.downloadAdd"):
        if k in item:
            v = item[k]
            if isinstance(v, list):
                urls.extend([u for u in v if u])
            elif isinstance(v, str) and v:
                urls.append(v)
    return urls

def filter_urls_by_ext(urls: Iterable[str], exts: Set[str]) -> List[str]:
    exts = {e.lower() for e in exts}
    filtered = []
    for url in urls:
        path = urlparse(url).path.lower()
        for ext in exts:
            if path.endswith(ext):
                filtered.append(url)
                break
    return filtered

def download_url(url: str, out_dir: Path, prefix: str = "") -> Optional[Path]:
    log_path = out_dir / "failed_downloads.log"
    fname = basename_from_url(url)
    if prefix:
        fname = f"{safe_filename(prefix)}_{fname}"
    dest = out_dir / fname
    if dest.exists():
        print(f"Já existe: {dest.name}, pulando...")
        return dest
    try:
        with requests.get(url, stream=True) as resp:
            resp.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in resp.iter_content(8192):
                    if chunk:
                        f.write(chunk)
        print(f"Baixado: {dest.name}")
        return dest
    except Exception as e:
        import errno
        if isinstance(e, OSError) and getattr(e, "errno", None) == errno.ENOSPC:
            with open(log_path, "a") as logf:
                logf.write(f"{url} - {e}\n")
        print(f"Erro ao baixar {url}: {e}")
        return None

def collect_urls_from_csv(csv_path: str, column: Optional[str]) -> List[str]:
    df = pd.read_csv(csv_path)
    possible_columns = [
        "mediaUrls/0",
        "videoMeta.downloadAddr",
        "videoMeta.downloadAdd",
        "downloadAddr",
        "downloadAdd",
        "videoUrl",
        "videoURL",
        "video_url",
    ]
    if column is None:
        col_found = None
        for col in possible_columns:
            if col in df.columns:
                col_found = col
                break
        if col_found is None:
            raise RuntimeError(f"Não foi possível detectar a coluna de URLs no CSV entre: {possible_columns}")
        column = col_found
    else:
        if column not in df.columns:
            raise RuntimeError(f"Coluna '{column}' não encontrada no CSV.")
    # Extract non-null strings
    urls = df[column].dropna().astype(str).tolist()
    # Deduplicate preserving order
    seen = set()
    dedup = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            dedup.append(u)
    return dedup

def main():
    ap = argparse.ArgumentParser(description="Baixa vídeos de videoMeta.downloadAdd/downloadAddr a partir de um actor run (dataset), KV Store do Apify ou CSV.")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--run-id", help="ID do run (ex.: fNRLtazmjfls9xX1N)")
    group.add_argument("--store-id", help="ID do KV Store")
    group.add_argument("--csv-path", help="Caminho para arquivo CSV contendo URLs")
    ap.add_argument("--csv-url-column", help="Nome da coluna CSV que contém URLs (auto detecta se não fornecido)")
    ap.add_argument("--token", required=True, help="API token do Apify")
    ap.add_argument("--output-dir", required=True, help="Pasta destino para os downloads")
    ap.add_argument("--max-workers", type=int, default=6, help="Downloads paralelos (padrão: 6)")
    ap.add_argument("--video-exts", nargs="+", default=[".mp4", ".mov", ".avi", ".mkv", ".webm"], help="Extensões de vídeo para filtrar URLs (padrão: .mp4 .mov .avi .mkv .webm)")
    ap.add_argument("--all-keys", action="store_true", help="Para KV Store: baixa todas as URLs encontradas sem filtrar por extensão")
    args = ap.parse_args()

    # Sempre usa a pasta 'videos' dentro de mariana_scraping
    out_dir = Path(__file__).parent / "videos"
    out_dir.mkdir(parents=True, exist_ok=True)

    urls: List[str] = []

    if args.run_id:
        print("Obtendo dataset do run...")
        dataset_id = get_default_dataset_id(args.run_id, args.token)
        print(f"Dataset: {dataset_id}")
        print("Listando itens do dataset e extraindo videoMeta.downloadAdd/downloadAddr ...")
        for item in iter_dataset_items(dataset_id, args.token):
            found = extract_video_urls_from_item(item)
            if found:
                urls.extend(found)
    elif args.store_id:
        print("Listando chaves do KV Store ...")
        items = list(iter_kv_store_keys(args.store_id, args.token))
        if not items:
            print("Nenhuma key encontrada no KV Store.")
            return
        video_exts = tuple(x.strip().lower() for x in args.video_exts)
        selected = []
        for it in items:
            key = it.get('key','')
            if args.all_keys or key.lower().endswith(video_exts):
                selected.append(get_kv_download_url(args.store_id, it, args.token))
        urls.extend(selected)
    else:
        # CSV input
        print("Coletando URLs do CSV ...")
        csv_urls = collect_urls_from_csv(args.csv_path, args.csv_url_column)
        urls.extend(csv_urls)

    if not urls:
        print("Nenhuma URL encontrada.")
        return

    # Deduplicação mantendo ordem
    seen = set()
    dedup = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            dedup.append(u)
    urls = dedup

    if not args.all_keys:
        urls = filter_urls_by_ext(urls, set(args.video_exts))

    if not urls:
        print("Nenhuma URL após filtro de extensões.")
        return

    print(f"Encontradas {len(urls)} URLs. Iniciando download ...")

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_workers) as ex:
        futures = [ex.submit(download_url, url, out_dir) for url in urls]
        concurrent.futures.wait(futures)

    print("Concluído.")

if __name__ == "__main__":
    main()