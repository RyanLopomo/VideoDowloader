import os
import shutil
import urllib.request
from io import BytesIO
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image
import yt_dlp

# -----------------------------
# FUNÇÃO DE DOWNLOAD
# -----------------------------
def _atualizar_progresso(d):
    if d.get("status") != "downloading":
        return

    total = d.get("total_bytes") or d.get("total_bytes_estimate")
    downloaded = d.get("downloaded_bytes", 0)
    if not total:
        return

    progresso = max(0.0, min(1.0, downloaded / total))
    progresso_bar.set(progresso)
    status.configure(text=f"Baixando... {progresso * 100:.1f}% ⏳")
    app.update_idletasks()

# -----------------------------
# FUNÇÃO DE BUSCA SOBRE O LINK
# -----------------------------
def _buscar_info():
    url = entrada.get().strip()
    if url == "":
        status.configure(text="Cole um link primeiro ❌")
        return

    status.configure(text="Buscando informações... 🔎")
    app.update_idletasks()

    try:
        with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True}) as ydl:
            info = ydl.extract_info(url, download=False)

        titulo_video.configure(text=info.get("title", ""))
        thumb_url = info.get("thumbnail")
        if thumb_url:
            with urllib.request.urlopen(thumb_url) as response:
                image_data = response.read()
            image = Image.open(BytesIO(image_data))
            image.thumbnail((220, 130))
            thumb = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
            thumbnail_label.configure(image=thumb, text="")
            thumbnail_label.image = thumb
        else:
            thumbnail_label.configure(image=None, text="Sem thumbnail disponível")
            thumbnail_label.image = None

        status.configure(text="Informações carregadas ✅")
    except Exception:
        status.configure(text="Erro ao buscar informações ❌")

# -----------------------------
# FUNÇÃO DE SELEÇÃO DE PASTA
# -----------------------------


def _selecionar_pasta():
    pasta = filedialog.askdirectory()
    if pasta:
        pasta_saida_var.set(pasta)

# -----------------------------
# FUNÇÃO DE DETERMINAR FORMATOS E QUALIDADES
# -----------------------------

def _formatos_selecionados():
    tipo = tipo_var.get()
    qualidade = qualidade_var.get()
    if tipo == "Vídeo":
        ffmpeg_disponivel = shutil.which("ffmpeg") is not None
        if not ffmpeg_disponivel:
            formatos_progressivos = {
                "Melhor disponível": "best",
                "1080p": "best[height<=1080]",
                "720p": "best[height<=720]",
                "480p": "best[height<=480]",
            }
            return formatos_progressivos.get(qualidade, "best"), None

        formatos_video = {
            "Melhor disponível": "best",
            "1080p": "bestvideo[height<=1080]+bestaudio/best",
            "720p": "bestvideo[height<=720]+bestaudio/best",
            "480p": "bestvideo[height<=480]+bestaudio/best",
        }
        return formatos_video.get(qualidade, "bestvideo+bestaudio/best"), None

    formatos_audio = {
        "320 kbps": "320",
        "192 kbps": "192",
        "128 kbps": "128",
    }
    return "bestaudio/best", formatos_audio.get(qualidade, "192")


def baixar_video():
    url = entrada.get().strip()

    if url == "":
        status.configure(text="Cole um link primeiro ❌")
        return

    try:
        pasta_saida = pasta_saida_var.get().strip() or "downloads"
        if not os.path.exists(pasta_saida):
            os.makedirs(pasta_saida, exist_ok=True)

        formato, audio_quality = _formatos_selecionados()
        opcoes = {
            "format": formato,
            "outtmpl": os.path.join(pasta_saida, "%(title)s.%(ext)s"),
            "progress_hooks": [_atualizar_progresso],
            "no_color": True,
        }
        if tipo_var.get() == "Vídeo":
            if "bestvideo" in formato:
                opcoes["merge_output_format"] = "mp4"
        else:
            opcoes["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": audio_quality,
                }
            ]

        progresso_bar.set(0)
        status.configure(text="Baixando... ⏳")
        app.update()

        with yt_dlp.YoutubeDL(opcoes) as ydl:
            ydl.download([url])

        progresso_bar.set(1)
        status.configure(text="Download finalizado ✅")

    except Exception as exc:
        status.configure(text=f"Erro no download ❌ {exc}")


# -----------------------------
# CONFIGURAÇÃO DO TEMA
# -----------------------------

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# -----------------------------
# CRIANDO A JANELA PRINCIPAL
# -----------------------------

app = ctk.CTk()
app.geometry("820x520")
app.title("YouTube Downloader")


# -----------------------------
# TÍTULO
# -----------------------------

titulo = ctk.CTkLabel(
    app,
    text="VIDEO DOWNLOADER",
    font=("Arial", 22),
)
titulo.pack(pady=15)


conteudo = ctk.CTkFrame(app)
conteudo.pack(fill="both", expand=True, padx=20, pady=10)

coluna_esquerda = ctk.CTkFrame(conteudo)
coluna_esquerda.pack(side="left", fill="both", expand=True, padx=(0, 15))

coluna_direita = ctk.CTkFrame(conteudo)
coluna_direita.pack(side="right", fill="both", expand=False)


# -----------------------------
# CAMPO DE URL
# -----------------------------

entrada = ctk.CTkEntry(
    coluna_esquerda,
    width=420,
    height=40,
    placeholder_text="Cole o link do vídeo aqui...",
)
entrada.pack(pady=10)

linha_info = ctk.CTkFrame(coluna_esquerda)
linha_info.pack(fill="x", padx=5)

buscar_info = ctk.CTkButton(
    linha_info,
    text="Buscar info",
    height=30,
    width=120,
    command=_buscar_info,
    font=("Arial", 15),
    corner_radius=8,
    border_width=1,
    border_color="Black",
)
buscar_info.pack(side="left", pady=10, padx=10)

titulo_video = ctk.CTkLabel(
    linha_info,
    text="",
    font=("Arial", 14),
    wraplength=330,
    justify="left",
)
titulo_video.pack(side="left", padx=10)


# -----------------------------
# BOTÃO DE DOWNLOAD
# -----------------------------

selecao_frame = ctk.CTkFrame(coluna_esquerda)
selecao_frame.pack(fill="x", pady=10)

tipo_var = ctk.StringVar(value="Vídeo")
tipo_label = ctk.CTkLabel(selecao_frame, text="Tipo:")
tipo_label.grid(row=0, column=0, padx=5, pady=5, sticky="w")
tipo_menu = ctk.CTkOptionMenu(
    selecao_frame,
    values=["Vídeo", "MP3"],
    variable=tipo_var,
)
tipo_menu.grid(row=0, column=1, padx=5, pady=5, sticky="w")

qualidade_var = ctk.StringVar(value="Melhor disponível")
qualidade_label = ctk.CTkLabel(selecao_frame, text="Qualidade:")
qualidade_label.grid(row=0, column=2, padx=5, pady=5, sticky="w")
qualidade_menu = ctk.CTkOptionMenu(
    selecao_frame,
    values=["Melhor disponível", "1080p", "720p", "480p"],
    variable=qualidade_var,
)
qualidade_menu.grid(row=0, column=3, padx=5, pady=5, sticky="w")


def _atualizar_qualidades(*_):
    if tipo_var.get() == "Vídeo":
        qualidade_menu.configure(values=["Melhor disponível", "1080p", "720p", "480p"])
        if qualidade_var.get() not in ["Melhor disponível", "1080p", "720p", "480p"]:
            qualidade_var.set("Melhor disponível")
    else:
        qualidade_menu.configure(values=["320 kbps", "192 kbps", "128 kbps"])
        if qualidade_var.get() not in ["320 kbps", "192 kbps", "128 kbps"]:
            qualidade_var.set("192 kbps")


tipo_var.trace_add("write", _atualizar_qualidades)
_atualizar_qualidades()


pasta_frame = ctk.CTkFrame(coluna_esquerda)
pasta_frame.pack(fill="x", pady=10)

pasta_saida_var = ctk.StringVar(value="downloads")
pasta_label = ctk.CTkLabel(pasta_frame, text="Destino:")
pasta_label.grid(row=0, column=0, padx=5, pady=5, sticky="w")
pasta_entry = ctk.CTkEntry(
    pasta_frame,
    textvariable=pasta_saida_var,
    width=300,
)
pasta_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")
pasta_botao = ctk.CTkButton(
    pasta_frame,
    text="Escolher pasta",
    command=_selecionar_pasta,
    width=140,
)
pasta_botao.grid(row=0, column=2, padx=5, pady=5)


botao = ctk.CTkButton(
    coluna_esquerda,
    text="Baixar",
    width=200,
    height=45,
    command=baixar_video,
)
botao.pack(pady=10)


progresso_bar = ctk.CTkProgressBar(coluna_esquerda, width=420)
progresso_bar.set(0)
progresso_bar.pack(pady=10)


# -----------------------------
# TEXTO DE STATUS
# -----------------------------

status = ctk.CTkLabel(
    coluna_esquerda,
    text="",
    font=("Arial", 14),
)
status.pack(pady=10)


thumbnail_label = ctk.CTkLabel(
    coluna_direita,
    text="Thumbnail",
    width=240,
    height=150,
)
thumbnail_label.pack(pady=15, padx=15)


# -----------------------------
# LOOP PRINCIPAL
# -----------------------------

app.mainloop()