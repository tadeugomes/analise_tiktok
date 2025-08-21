import pandas as pd

def analyze_dataset(csv_path, top_n=5):
    """
    Analyzes a TikTok dataset from a CSV file to find top posts by engagement.

    Args:
        csv_path (str): The path to the CSV file.
        top_n (int): The number of top posts to retrieve for each category.
    """
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        print(f"Error: The file was not found at {csv_path}")
        return

    # --- Column Name Mapping ---
    # Adjust these if your CSV has different column names
    like_col = 'diggCount'
    comment_col = 'commentCount'
    view_col = 'playCount' # Placeholder, will check if it exists
    video_url_col = 'webVideoUrl' # Or 'videoUrl', 'postUrl', etc.
    author_col = 'authorMeta/name'
    description_col = 'text'

    # --- Check for Column Existence ---
    required_cols = {like_col, comment_col, author_col, description_col}
    if not required_cols.issubset(df.columns):
        print("Error: The CSV file is missing one or more required columns.")
        print(f"Required columns: {required_cols}")
        print(f"Available columns: {list(df.columns)}")
        return

    # Check for view and video URL columns, and adapt if they are missing
    has_views = view_col in df.columns
    has_video_url = video_url_col in df.columns

    # --- Analysis ---
    print("--- Análise do Dataset TikTok ---")

    # Top by Likes
    print(f"\n🏆 Top {top_n} Postagens por Likes ({like_col}) 🏆")
    top_likes = df.nlargest(top_n, like_col)
    for index, row in top_likes.iterrows():
        print(f"  - Likes: {row[like_col]:,} | Autor: @{row[author_col]}")
        print(f"    Descrição: {row[description_col][:80]}...")
        if has_video_url and pd.notna(row[video_url_col]):
            print(f"    Link: {row[video_url_col]}")
        else:
            print("    Link: (URL do vídeo não encontrada no dataset)")
        print("-" * 20)


    # Top by Comments
    print(f"\n💬 Top {top_n} Postagens por Comentários ({comment_col}) 💬")
    top_comments = df.nlargest(top_n, comment_col)
    for index, row in top_comments.iterrows():
        print(f"  - Comentários: {row[comment_col]:,} | Autor: @{row[author_col]}")
        print(f"    Descrição: {row[description_col][:80]}...")
        if has_video_url and pd.notna(row[video_url_col]):
            print(f"    Link: {row[video_url_col]}")
        else:
            print("    Link: (URL do vídeo não encontrada no dataset)")
        print("-" * 20)


    # Top by Views (if column exists)
    if has_views:
        print(f"\n👀 Top {top_n} Postagens por Visualizações ({view_col}) 👀")
        top_views = df.nlargest(top_n, view_col)
        for index, row in top_views.iterrows():
            print(f"  - Visualizações: {row[view_col]:,} | Autor: @{row[author_col]}")
            print(f"    Descrição: {row[description_col][:80]}...")
            if has_video_url and pd.notna(row[video_url_col]):
                print(f"    Link: {row[video_url_col]}")
            else:
                print("    Link: (URL do vídeo não encontrada no dataset)")
            print("-" * 20)
    else:
        print(f"\n⚠️ Coluna de visualizações ('{view_col}') não encontrada. Pulando análise de visualizações.")


    # --- Sugestões para Análises Futuras ---
    print("\n--- 💡 Sugestões para Análises Futuras 💡 ---\n")
    print("1.  **Análise de Hashtags:** Quais hashtags estão associadas a um maior engajamento?")
    print("2.  **Melhores Horários para Postar:** Existe uma correlação entre a data/hora da postagem (`createTime`) e o engajamento?")
    print("3.  **Análise de Músicas:** Qual o impacto das músicas (`musicMeta/musicName`) no sucesso dos vídeos?")
    print("4.  **Análise de Sentimento:** Analisar os textos das descrições (`text`) para identificar o sentimento (positivo, negativo, neutro) e sua relação com o engajamento.")
    print("5.  **Performance de Autores:** Quais autores (`authorMeta/name`) têm a melhor performance geral (média de likes, comentários, etc.)?")
    print("6.  **Análise de Efeitos/Stickers:** Os vídeos que utilizam stickers (`effectStickers`) têm maior engajamento?")

if __name__ == '__main__':
    # O caminho para o seu arquivo CSV
    csv_file_path = 'dataset_tiktok-scraper_2025-08-15_19-11-16-365.csv'
    analyze_dataset(csv_file_path)
