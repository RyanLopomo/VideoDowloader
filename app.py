import os
import shutil
import threading
import urllib.request
from io import BytesIO
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image
import yt_dlp


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


APP_NAME = "Axis Downloader"
DOWNLOAD_DIR = "downloads"

COLORS = {
    "bg": "#050507",
    "panel": "#0E0E12",
    "panel_2": "#15151C",
    "border": "#2A2A35",
    "text": "#F5F5F7",
    "muted": "#A1A1AA",
    "primary": "#7C3AED",
    "primary_hover": "#6D28D9",
    "success": "#22C55E",
    "danger": "#EF4444",
}


app = ctk.CTk()
app.geometry("1120x700")
app.minsize(1000, 650)
app.title(APP_NAME)
app.configure(fg_color=COLORS["bg"])

thumbnail_image = None


def clear_screen():
    for widget in app.winfo_children():
        widget.destroy()


def set_status(text, color=None):
    status_label.configure(text=text, text_color=color or COLORS["muted"])


def show_splash():
    clear_screen()

    splash = ctk.CTkFrame(app, fg_color=COLORS["bg"])
    splash.pack(fill="both", expand=True)

    icon = ctk.CTkLabel(
        splash,
        text="↓",
        width=120,
        height=120,
        corner_radius=36,
        fg_color=COLORS["panel_2"],
        text_color=COLORS["primary"],
        font=("Segoe UI", 70, "bold"),
    )
    icon.place(relx=0.5, rely=0.42, anchor="center")

    title = ctk.CTkLabel(
        splash,
        text="AXIS DOWNLOADER",
        text_color=COLORS["text"],
        font=("Segoe UI", 30, "bold"),
    )
    title.place(relx=0.5, rely=0.58, anchor="center")

    subtitle = ctk.CTkLabel(
        splash,
        text="Premium Video Experience",
        text_color=COLORS["muted"],
        font=("Segoe UI", 14),
    )
    subtitle.place(relx=0.5, rely=0.63, anchor="center")

    bar = ctk.CTkProgressBar(
        splash,
        width=280,
        height=8,
        corner_radius=999,
        fg_color=COLORS["panel_2"],
        progress_color=COLORS["primary"],
    )
    bar.set(0)
    bar.place(relx=0.5, rely=0.72, anchor="center")

    progress = 0

    def loading():
        nonlocal progress
        progress += 0.025
        bar.set(progress)

        if progress < 1:
            app.after(25, loading)
        else:
            show_main_app()

    loading()


def atualizar_progresso(d):
    if d.get("status") != "downloading":
        return

    total = d.get("total_bytes") or d.get("total_bytes_estimate")
    downloaded = d.get("downloaded_bytes", 0)

    if not total:
        return

    progresso = max(0.0, min(1.0, downloaded / total))
    progress_bar.set(progresso)
    percent_label.configure(text=f"{progresso * 100:.1f}%")
    set_status("Baixando arquivo...")

    app.update_idletasks()


def escolher_pasta():
    pasta = filedialog.askdirectory()
    if pasta:
        folder_var.set(pasta)


def atualizar_qualidades(*_):
    if type_var.get() == "Vídeo":
        quality_menu.configure(values=["Melhor disponível", "1080p", "720p", "480p"])
        if quality_var.get() not in ["Melhor disponível", "1080p", "720p", "480p"]:
            quality_var.set("Melhor disponível")
    else:
        quality_menu.configure(values=["320 kbps", "192 kbps", "128 kbps"])
        if quality_var.get() not in ["320 kbps", "192 kbps", "128 kbps"]:
            quality_var.set("192 kbps")


def formatos_selecionados():
    tipo = type_var.get()
    qualidade = quality_var.get()

    if tipo == "Vídeo":
        ffmpeg_ok = shutil.which("ffmpeg") is not None

        if ffmpeg_ok:
            formatos = {
                "Melhor disponível": "bestvideo+bestaudio/best",
                "1080p": "bestvideo[height<=1080]+bestaudio/best",
                "720p": "bestvideo[height<=720]+bestaudio/best",
                "480p": "bestvideo[height<=480]+bestaudio/best",
            }
        else:
            formatos = {
                "Melhor disponível": "best",
                "1080p": "best[height<=1080]",
                "720p": "best[height<=720]",
                "480p": "best[height<=480]",
            }

        return formatos.get(qualidade, "best"), None

    audio = {
        "320 kbps": "320",
        "192 kbps": "192",
        "128 kbps": "128",
    }

    return "bestaudio/best", audio.get(qualidade, "192")


def buscar_info_thread():
    threading.Thread(target=buscar_info, daemon=True).start()


def baixar_thread():
    threading.Thread(target=baixar_video, daemon=True).start()


def limpar():
    url_entry.delete(0, "end")
    title_label.configure(text="Nenhum vídeo selecionado")
    channel_label.configure(text="Canal aparecerá aqui")
    duration_label.configure(text="--:--")
    thumbnail_label.configure(image=None, text="Cole um link para visualizar o vídeo")
    progress_bar.set(0)
    percent_label.configure(text="0%")
    set_status("Aguardando ação...")


def buscar_info():
    global thumbnail_image

    url = url_entry.get().strip()

    if not url:
        set_status("Cole um link primeiro.", COLORS["danger"])
        return

    set_status("Buscando informações do vídeo...")
    search_button.configure(state="disabled", text="Buscando...")

    try:
        with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True}) as ydl:
            info = ydl.extract_info(url, download=False)

        title = info.get("title", "Título não encontrado")
        uploader = info.get("uploader", "Canal desconhecido")
        duration = info.get("duration")

        title_label.configure(text=title)
        channel_label.configure(text=uploader)

        if duration:
            minutes = duration // 60
            seconds = duration % 60
            duration_label.configure(text=f"{minutes}:{seconds:02d}")
        else:
            duration_label.configure(text="--:--")

        thumb_url = info.get("thumbnail")

        if thumb_url:
            with urllib.request.urlopen(thumb_url) as response:
                image_data = response.read()

            image = Image.open(BytesIO(image_data)).convert("RGB")
            image.thumbnail((460, 270))

            thumbnail_image = ctk.CTkImage(
                light_image=image,
                dark_image=image,
                size=(460, 270),
            )

            thumbnail_label.configure(image=thumbnail_image, text="")
        else:
            thumbnail_label.configure(image=None, text="Sem preview disponível")

        set_status("Vídeo carregado. Pronto para baixar.", COLORS["success"])

    except Exception as exc:
        set_status(f"Erro ao buscar vídeo: {exc}", COLORS["danger"])

    finally:
        search_button.configure(state="normal", text="Buscar vídeo")


def baixar_video():
    url = url_entry.get().strip()

    if not url:
        set_status("Cole um link primeiro.", COLORS["danger"])
        return

    pasta_saida = folder_var.get().strip() or DOWNLOAD_DIR
    os.makedirs(pasta_saida, exist_ok=True)

    formato, audio_quality = formatos_selecionados()

    opcoes = {
        "format": formato,
        "outtmpl": os.path.join(pasta_saida, "%(title)s.%(ext)s"),
        "progress_hooks": [atualizar_progresso],
        "no_color": True,
        "quiet": True,
    }

    if type_var.get() == "Vídeo":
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

    try:
        download_button.configure(state="disabled", text="Baixando...")
        progress_bar.set(0)
        percent_label.configure(text="0%")
        set_status("Iniciando download...")

        with yt_dlp.YoutubeDL(opcoes) as ydl:
            ydl.download([url])

        progress_bar.set(1)
        percent_label.configure(text="100%")
        set_status("Download finalizado com sucesso.", COLORS["success"])

    except Exception as exc:
        set_status(f"Erro no download: {exc}", COLORS["danger"])

    finally:
        download_button.configure(state="normal", text="Baixar agora")


def show_main_app():
    global url_entry, search_button, download_button
    global type_var, quality_var, folder_var, quality_menu
    global progress_bar, percent_label, status_label
    global title_label, channel_label, duration_label, thumbnail_label

    clear_screen()

    root = ctk.CTkFrame(app, fg_color=COLORS["bg"])
    root.pack(fill="both", expand=True, padx=28, pady=24)

    header = ctk.CTkFrame(root, fg_color="transparent")
    header.pack(fill="x", pady=(0, 24))

    brand_box = ctk.CTkFrame(header, fg_color="transparent")
    brand_box.pack(side="left")

    logo = ctk.CTkLabel(
        brand_box,
        text="↓",
        width=46,
        height=46,
        corner_radius=16,
        fg_color=COLORS["panel_2"],
        text_color=COLORS["primary"],
        font=("Segoe UI", 28, "bold"),
    )
    logo.pack(side="left", padx=(0, 12))

    brand_text = ctk.CTkFrame(brand_box, fg_color="transparent")
    brand_text.pack(side="left")

    ctk.CTkLabel(
        brand_text,
        text="Axis Downloader",
        text_color=COLORS["text"],
        font=("Segoe UI", 24, "bold"),
    ).pack(anchor="w")

    ctk.CTkLabel(
        brand_text,
        text="Central premium para baixar vídeos e áudio",
        text_color=COLORS["muted"],
        font=("Segoe UI", 13),
    ).pack(anchor="w")

    clear_btn = ctk.CTkButton(
        header,
        text="Limpar",
        width=88,
        height=38,
        corner_radius=14,
        fg_color=COLORS["panel_2"],
        hover_color="#20202A",
        command=limpar,
    )
    clear_btn.pack(side="right")

    main = ctk.CTkFrame(root, fg_color="transparent")
    main.pack(fill="both", expand=True)

    left = ctk.CTkFrame(
        main,
        fg_color=COLORS["panel"],
        corner_radius=30,
        border_width=1,
        border_color=COLORS["border"],
    )
    left.pack(side="left", fill="both", expand=True, padx=(0, 18))

    right = ctk.CTkFrame(
        main,
        fg_color=COLORS["panel"],
        corner_radius=30,
        border_width=1,
        border_color=COLORS["border"],
        width=500,
    )
    right.pack(side="right", fill="both")

    left_content = ctk.CTkFrame(left, fg_color="transparent")
    left_content.pack(fill="both", expand=True, padx=28, pady=28)

    ctk.CTkLabel(
        left_content,
        text="Cole um link e baixe com qualidade máxima.",
        text_color=COLORS["text"],
        font=("Segoe UI", 28, "bold"),
        wraplength=560,
        justify="left",
    ).pack(anchor="w", pady=(0, 8))

    ctk.CTkLabel(
        left_content,
        text="Interface elegante, processo simples e controle total do formato.",
        text_color=COLORS["muted"],
        font=("Segoe UI", 15),
    ).pack(anchor="w", pady=(0, 24))

    ctk.CTkLabel(
        left_content,
        text="Link do vídeo",
        text_color=COLORS["text"],
        font=("Segoe UI", 14, "bold"),
    ).pack(anchor="w", pady=(0, 8))

    url_entry = ctk.CTkEntry(
        left_content,
        height=52,
        placeholder_text="Cole aqui o link do vídeo...",
        fg_color=COLORS["panel_2"],
        border_color=COLORS["border"],
        border_width=1,
        corner_radius=16,
        font=("Segoe UI", 15),
    )
    url_entry.pack(fill="x", pady=(0, 18))

    buttons_row = ctk.CTkFrame(left_content, fg_color="transparent")
    buttons_row.pack(fill="x", pady=(0, 22))

    search_button = ctk.CTkButton(
        buttons_row,
        text="Buscar vídeo",
        command=buscar_info_thread,
        height=46,
        width=150,
        corner_radius=16,
        fg_color=COLORS["panel_2"],
        hover_color="#20202A",
        font=("Segoe UI", 14, "bold"),
    )
    search_button.pack(side="left", padx=(0, 12))

    download_button = ctk.CTkButton(
        buttons_row,
        text="Baixar agora",
        command=baixar_thread,
        height=46,
        width=170,
        corner_radius=16,
        fg_color=COLORS["primary"],
        hover_color=COLORS["primary_hover"],
        font=("Segoe UI", 14, "bold"),
    )
    download_button.pack(side="left")

    options_card = ctk.CTkFrame(
        left_content,
        fg_color=COLORS["panel_2"],
        corner_radius=22,
        border_width=1,
        border_color=COLORS["border"],
    )
    options_card.pack(fill="x", pady=(0, 22), ipady=10)

    type_var = ctk.StringVar(value="Vídeo")
    quality_var = ctk.StringVar(value="Melhor disponível")
    folder_var = ctk.StringVar(value=DOWNLOAD_DIR)

    ctk.CTkLabel(
        options_card,
        text="Formato",
        text_color=COLORS["muted"],
        font=("Segoe UI", 13),
    ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 4))

    type_menu = ctk.CTkOptionMenu(
        options_card,
        values=["Vídeo", "MP3"],
        variable=type_var,
        height=42,
        corner_radius=14,
        fg_color=COLORS["panel"],
        button_color=COLORS["primary"],
        button_hover_color=COLORS["primary_hover"],
    )
    type_menu.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 16))

    ctk.CTkLabel(
        options_card,
        text="Qualidade",
        text_color=COLORS["muted"],
        font=("Segoe UI", 13),
    ).grid(row=0, column=1, sticky="w", padx=18, pady=(16, 4))

    quality_menu = ctk.CTkOptionMenu(
        options_card,
        values=["Melhor disponível", "1080p", "720p", "480p"],
        variable=quality_var,
        height=42,
        corner_radius=14,
        fg_color=COLORS["panel"],
        button_color=COLORS["primary"],
        button_hover_color=COLORS["primary_hover"],
    )
    quality_menu.grid(row=1, column=1, sticky="ew", padx=18, pady=(0, 16))

    options_card.grid_columnconfigure(0, weight=1)
    options_card.grid_columnconfigure(1, weight=1)

    type_var.trace_add("write", atualizar_qualidades)
    atualizar_qualidades()

    ctk.CTkLabel(
        left_content,
        text="Pasta de destino",
        text_color=COLORS["text"],
        font=("Segoe UI", 14, "bold"),
    ).pack(anchor="w", pady=(0, 8))

    folder_row = ctk.CTkFrame(left_content, fg_color="transparent")
    folder_row.pack(fill="x", pady=(0, 22))

    folder_entry = ctk.CTkEntry(
        folder_row,
        textvariable=folder_var,
        height=46,
        fg_color=COLORS["panel_2"],
        border_color=COLORS["border"],
        border_width=1,
        corner_radius=16,
    )
    folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

    ctk.CTkButton(
        folder_row,
        text="Escolher",
        command=escolher_pasta,
        width=120,
        height=46,
        corner_radius=16,
        fg_color=COLORS["panel_2"],
        hover_color="#20202A",
    ).pack(side="right")

    progress_box = ctk.CTkFrame(left_content, fg_color="transparent")
    progress_box.pack(fill="x", side="bottom")

    progress_top = ctk.CTkFrame(progress_box, fg_color="transparent")
    progress_top.pack(fill="x", pady=(0, 8))

    status_label = ctk.CTkLabel(
        progress_top,
        text="Aguardando ação...",
        text_color=COLORS["muted"],
        font=("Segoe UI", 14),
    )
    status_label.pack(side="left")

    percent_label = ctk.CTkLabel(
        progress_top,
        text="0%",
        text_color=COLORS["muted"],
        font=("Segoe UI", 14, "bold"),
    )
    percent_label.pack(side="right")

    progress_bar = ctk.CTkProgressBar(
        progress_box,
        height=12,
        corner_radius=999,
        fg_color=COLORS["panel_2"],
        progress_color=COLORS["primary"],
    )
    progress_bar.set(0)
    progress_bar.pack(fill="x")

    right_content = ctk.CTkFrame(right, fg_color="transparent")
    right_content.pack(fill="both", expand=True, padx=24, pady=24)

    ctk.CTkLabel(
        right_content,
        text="Preview",
        text_color=COLORS["text"],
        font=("Segoe UI", 18, "bold"),
    ).pack(anchor="w", pady=(0, 14))

    thumbnail_container = ctk.CTkFrame(
        right_content,
        fg_color=COLORS["panel_2"],
        corner_radius=24,
        border_width=1,
        border_color=COLORS["border"],
        width=460,
        height=270,
    )
    thumbnail_container.pack(fill="x", pady=(0, 20))
    thumbnail_container.pack_propagate(False)

    thumbnail_label = ctk.CTkLabel(
        thumbnail_container,
        text="Cole um link para visualizar o vídeo",
        text_color=COLORS["muted"],
        font=("Segoe UI", 14),
    )
    thumbnail_label.pack(expand=True)

    info_card = ctk.CTkFrame(
        right_content,
        fg_color=COLORS["panel_2"],
        corner_radius=24,
        border_width=1,
        border_color=COLORS["border"],
    )
    info_card.pack(fill="x")

    title_label = ctk.CTkLabel(
        info_card,
        text="Nenhum vídeo selecionado",
        text_color=COLORS["text"],
        font=("Segoe UI", 17, "bold"),
        wraplength=420,
        justify="left",
    )
    title_label.pack(anchor="w", padx=18, pady=(18, 8))

    channel_label = ctk.CTkLabel(
        info_card,
        text="Canal aparecerá aqui",
        text_color=COLORS["muted"],
        font=("Segoe UI", 14),
    )
    channel_label.pack(anchor="w", padx=18, pady=(0, 14))

    duration_pill = ctk.CTkFrame(
        info_card,
        fg_color=COLORS["panel"],
        corner_radius=999,
    )
    duration_pill.pack(anchor="w", padx=18, pady=(0, 18))

    duration_label = ctk.CTkLabel(
        duration_pill,
        text="--:--",
        text_color=COLORS["muted"],
        padx=14,
        pady=6,
        font=("Segoe UI", 13, "bold"),
    )
    duration_label.pack()


show_splash()
app.mainloop()