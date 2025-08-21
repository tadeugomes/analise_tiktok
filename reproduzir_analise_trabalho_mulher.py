#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script para reprodução da análise de postagens sobre trabalho feminino em dataset do TikTok.
Gera tabelas, gráficos e relatórios em Word.
"""

import argparse
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from collections import Counter
from docx import Document

# =============================
# Funções auxiliares
# =============================

def normalizar_valores(x):
    if pd.isna(x):
        return x
    if x >= 1e6:
        return f"{x/1e6:.1f}M"
    elif x >= 1e3:
        return f"{x/1e3:.1f}K"
    else:
        return str(int(x))

def extrair_hashtags(texto):
    if pd.isna(texto):
        return []
    return [t.strip() for t in texto.split() if t.startswith('#')]

# =============================
# Pipeline principal
# =============================

def analisar(csv_path, out_dir):
    df = pd.read_csv(csv_path)
    
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)

    # Deduplicação
    if 'id' in df.columns:
        df = df.drop_duplicates(subset='id')
    
    # Normalizar métricas
    metricas = ['diggCount','shareCount','playCount','commentCount']
    for m in metricas:
        if m in df.columns:
            df[m + '_norm'] = df[m].apply(normalizar_valores)
    
    # Criar engajamento total
    if set(metricas).issubset(df.columns):
        df['engaj_total'] = df['diggCount'] + df['shareCount'] + df['playCount'] + df['commentCount']
    
    # Exportar top20 por métrica
    writer = pd.ExcelWriter(os.path.join(out_dir, 'top20_posts_engajamento.xlsx'), engine='openpyxl')
    for m in metricas + ['engaj_total']:
        if m in df.columns:
            top20 = df.sort_values(by=m, ascending=False).head(20)
            top20.to_excel(writer, sheet_name=m, index=False)
    writer.close()

    # Salvar consolidado
    df.to_excel(os.path.join(out_dir, 'consolidado_todos_os_posts.xlsx'), index=False)

    # Identificação de posts sobre trabalho feminino
    termos_fem = ['mulher','mulheres','doméstico','doméstica','cuidado','cuidadora','trabalho feminino']
    mask_fem = df['text'].str.lower().fillna('').apply(lambda x: any(t in x for t in termos_fem))
    df_fem = df[mask_fem]

    # Extração de hashtags do tema
    hashtags = Counter()
    df_fem['hashtags'] = df_fem['text'].apply(extrair_hashtags)
    for hs in df_fem['hashtags']:
        hashtags.update(hs)
    hashtags_df = pd.DataFrame(hashtags.most_common(20), columns=['hashtag','freq'])
    hashtags_df.to_csv(os.path.join(out_dir,'hashtags_feminino.csv'), index=False)

    # Perfil de autores
    if 'authorMeta.name' in df.columns:
        autores = df_fem.groupby('authorMeta.name').agg({'id':'count','engaj_total':'mean'}).reset_index()
        autores.to_csv(os.path.join(out_dir,'autores_feminino.csv'), index=False)

    # Comparação Feminino x Masculino x Neutro
    termos_masc = ['homem','homens','trabalho masculino']
    mask_masc = df['text'].str.lower().fillna('').apply(lambda x: any(t in x for t in termos_masc))
    df_masc = df[mask_masc]
    df_neutro = df[~(mask_fem | mask_masc)]

    comp = pd.DataFrame({
        'categoria': ['feminino','masculino','neutro'],
        'n_posts': [len(df_fem), len(df_masc), len(df_neutro)],
        'engaj_medio': [df_fem['engaj_total'].mean(), df_masc['engaj_total'].mean(), df_neutro['engaj_total'].mean()]
    })
    comp.to_csv(os.path.join(out_dir,'comparacao_categorias.csv'), index=False)

    # Gráficos
    plt.figure(figsize=(6,4))
    plt.bar(comp['categoria'], comp['engaj_medio'])
    plt.title('Engajamento médio por categoria')
    plt.ylabel('Engajamento médio')
    plt.savefig(os.path.join(out_dir,'engajamento_medio.png'))
    plt.close()

    plt.figure(figsize=(6,4))
    plt.bar(comp['categoria'], comp['n_posts'])
    plt.title('Número de postagens por categoria')
    plt.ylabel('Nº posts')
    plt.savefig(os.path.join(out_dir,'num_posts.png'))
    plt.close()

    # Relatório em Word
    doc = Document()
    doc.add_heading('Relatório de Análise - Trabalho Feminino', level=0)
    doc.add_paragraph('Este relatório apresenta os principais resultados obtidos a partir da análise do dataset TikTok.')
    
    doc.add_heading('Top 20 por Métrica', level=1)
    doc.add_paragraph('Foram geradas planilhas com os 20 posts de maior engajamento em cada métrica.')

    doc.add_heading('Hashtags Frequentes', level=1)
    table = doc.add_table(rows=1, cols=2)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Hashtag'
    hdr_cells[1].text = 'Frequência'
    for _, row in hashtags_df.iterrows():
        cells = table.add_row().cells
        cells[0].text = row['hashtag']
        cells[1].text = str(row['freq'])

    doc.add_heading('Comparação de Categorias', level=1)
    table2 = doc.add_table(rows=1, cols=3)
    hdr_cells = table2.rows[0].cells
    hdr_cells[0].text = 'Categoria'
    hdr_cells[1].text = 'Nº de posts'
    hdr_cells[2].text = 'Engajamento médio'
    for _, row in comp.iterrows():
        cells = table2.add_row().cells
        cells[0].text = row['categoria']
        cells[1].text = str(row['n_posts'])
        cells[2].text = f"{row['engaj_medio']:.1f}"

    doc.save(os.path.join(out_dir,'relatorio_word.docx'))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reprodução da análise de trabalho feminino em TikTok.")
    parser.add_argument("--csv", required=True, help="Caminho para o arquivo CSV do dataset.")
    parser.add_argument("--out", required=True, help="Diretório de saída.")
    args = parser.parse_args()

    analisar(args.csv, args.out)
