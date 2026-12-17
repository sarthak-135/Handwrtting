"""Modern, Clean Handwriting Studio UI with Bright Orange Styling.
Run: python app.py
"""
import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import cv2
import numpy as np
from PIL import Image, ImageTk
from handwriting import render

# Enable high-DPI awareness on Windows for crisp fonts and borders
try:
    from ctypes import windll

    windll.shcore.SetProcessDpiAwareness(1)
except (ImportError, AttributeError, OSError):
    pass

# Theme Colors
BG_MAIN = "#F1F5F9"         # Cool light grey background
BG_CARD = "#FFFFFF"         # Card background
BORDER_COLOR = "#E2E8F0"    # Subtle container border
BORDER_FOCUS = "#FF8533"    # Orange focus border
TEXT_MAIN = "#0F172A"       # Crisp dark slate
TEXT_MUTED = "#64748B"      # Subdued slate
TEXT_LIGHT = "#94A3B8"      # Light placeholder text

# Bright Orange Hero Palette
ORANGE_PRIMARY = "#FF5500"     # Vibrant electric orange
ORANGE_HOVER = "#FF6F22"       # Bright hover orange
ORANGE_ACTIVE = "#D94400"      # Pressed dark orange

ORANGE_SEC = "#FF7A00"         # Warm secondary orange
ORANGE_SEC_HOVER = "#FF9224"   # Secondary hover
ORANGE_SEC_ACTIVE = "#D46200"  # Secondary active

ORANGE_TINT = "#FFF7ED"        # 5% orange wash for highlights
ORANGE_LINE = "#FDBA74"        # Soft orange outline

# Typography
FONT_BRAND = ("Segoe UI", 14, "bold")
FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_HEADING = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_SMALL_BOLD = ("Segoe UI", 9, "bold")
FONT_EDITOR = ("Segoe UI", 10)

SAMPLE_TEXT = (
    "The quick brown fox jumps over the lazy dog.\n\n"
    "Handwriting gives each word a human touch that standard digital fonts cannot replicate. "
    "Every stroke and subtle imperfection captures warmth, individuality, and personal care."
)

current = {
    "img": None,
    "orig_w": 0,
    "orig_h": 0,
    "tkimg": None,
    "resize_job": None,
}


def make_flat_button(parent, text, command, bg=ORANGE_PRIMARY, hover_bg=ORANGE_HOVER,
                     active_bg=ORANGE_ACTIVE, fg="#FFFFFF", font=FONT_BOLD,
                     padx=16, pady=9, cursor="hand2"):
    """Create a sleek, flat button with instant hover feedback."""
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        font=font,
        bg=bg,
        fg=fg,
        activebackground=active_bg,
        activeforeground=fg,
        relief="flat",
        bd=0,
        cursor=cursor,
        padx=padx,
        pady=pady
    )

    def on_enter(_):
        if btn["state"] != "disabled":
            btn.configure(bg=hover_bg)

    def on_leave(_):
        if btn["state"] != "disabled":
            btn.configure(bg=bg)

    def on_press(_):
        if btn["state"] != "disabled":
            btn.configure(bg=active_bg)

    def on_release(_):
        if btn["state"] != "disabled":
            btn.configure(bg=hover_bg)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<ButtonPress-1>", on_press)
    btn.bind("<ButtonRelease-1>", on_release)
    return btn


def update_word_count(*_):
    """Update live text statistics."""
    content = box.get("1.0", "end-1c")
    words = len(content.split())
    chars = len(content)
    stats_label.configure(text=f"{words} words  •  {chars} characters")


def insert_sample():
    """Insert sample text into the editor."""
    box.delete("1.0", "end")
    box.insert("1.0", SAMPLE_TEXT)
    update_word_count()
    status_var.set("Sample text loaded. Click '⚡ Generate Handwriting' to preview.")


def clear_text():
    """Clear the editor content."""
    box.delete("1.0", "end")
    update_word_count()
    status_var.set("Text cleared.")


def update_preview_display():
    """Scale and render the current image into the preview container."""
    if current["img"] is None:
        return

    cw = preview_container.winfo_width()
    ch = preview_container.winfo_height()

    # Fallback to reasonable bounds if container isn't rendered yet
    if cw < 50 or ch < 50:
        cw, ch = 680, 720

    # Leave a comfortable padding inside the preview panel
    pad = 24
    avail_w = max(50, cw - pad * 2)
    avail_h = max(50, ch - pad * 2)

    h, w = current["orig_h"], current["orig_w"]
    scale = min(avail_w / w, avail_h / h)
    disp_w = max(1, int(w * scale))
    disp_h = max(1, int(h * scale))

    pil_img = Image.fromarray(current["img"]).resize((disp_w, disp_h), Image.LANCZOS)
    tkimg = ImageTk.PhotoImage(pil_img)

    current["tkimg"] = tkimg
    preview_label.configure(image=tkimg, text="")
    empty_frame.place_forget()
    preview_label.place(relx=0.5, rely=0.5, anchor="center")


def on_preview_resize(_):
    """Debounce resize events to keep the UI smooth and responsive."""
    if current["img"] is None:
        return
    if current["resize_job"]:
        root.after_cancel(current["resize_job"])
    current["resize_job"] = root.after(50, update_preview_display)


def generate():
    """Render the handwritten page from input text."""
    text = box.get("1.0", "end").strip()
    if not text:
        messagebox.showinfo("Enter Text", "Please enter some text in the box to generate handwriting.")
        return

    status_var.set("Rendering authentic handwriting...")
    btn_generate.configure(text="⏳ Generating...", state="disabled")
    root.update_idletasks()

    start_time = time.time()
    try:
        img = render(text, seed=None, ruled=ruled.get())
        elapsed = time.time() - start_time

        current["img"] = img
        current["orig_h"], current["orig_w"] = img.shape[:2]

        update_preview_display()

        status_var.set(f"Ready  •  Rendered in {elapsed:.2f}s  •  Page: {img.shape[1]}×{img.shape[0]} px")
        badge_meta.configure(text=f"{img.shape[1]} × {img.shape[0]} px  |  {len(text.split())} words")
        badge_meta.pack(side="right", padx=12)
    except Exception as exc:
        messagebox.showerror("Render Error", f"An error occurred while generating handwriting:\n{exc}")
        status_var.set("Generation failed.")
    finally:
        btn_generate.configure(text="⚡ Generate Handwriting", state="normal")


def save():
    """Save the full-resolution rendered page to a file."""
    if current["img"] is None:
        messagebox.showinfo("No Document", "Please generate a handwriting preview first before saving.")
        return

    path = filedialog.asksaveasfilename(
        title="Save Handwritten Document",
        defaultextension=".png",
        filetypes=[
            ("PNG Image (*.png)", "*.png"),
            ("JPEG Image (*.jpg)", "*.jpg")
        ]
    )
    if path:
        try:
            cv2.imwrite(path, cv2.cvtColor(current["img"], cv2.COLOR_RGB2BGR))
            filename = os.path.basename(path)
            status_var.set(f"Successfully saved high-resolution image to '{filename}'")
            messagebox.showinfo("Saved", f"Handwritten document saved successfully!\n\nLocation: {path}")
        except Exception as exc:
            messagebox.showerror("Save Failed", f"Could not save file:\n{exc}")


# -----------------------------
# Main Application Window Setup
# -----------------------------
root = tk.Tk()
root.title("Handwriting Studio — Realistic Handwriting Generator")
root.geometry("1160x780")
root.minsize(980, 620)
root.configure(bg=BG_MAIN)

# Top Brand Header Bar
header_bar = tk.Frame(root, bg=BG_CARD, height=64, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
header_bar.pack(side="top", fill="x")
header_bar.pack_propagate(False)

header_content = tk.Frame(header_bar, bg=BG_CARD)
header_content.pack(fill="both", expand=True, padx=20)

brand_icon = tk.Label(header_content, text="✍️", font=("Segoe UI Emoji", 16), bg=BG_CARD)
brand_icon.pack(side="left", pady=12)

title_box = tk.Frame(header_content, bg=BG_CARD)
title_box.pack(side="left", padx=10, pady=10)

title_lbl = tk.Label(title_box, text="Handwriting Studio", font=FONT_BRAND, fg=TEXT_MAIN, bg=BG_CARD)
title_lbl.pack(anchor="w")

sub_lbl = tk.Label(title_box, text="Turn typed text into natural, realistic handwritten pages",
                   font=FONT_SMALL, fg=TEXT_MUTED, bg=BG_CARD)
sub_lbl.pack(anchor="w")

# Right header metadata tag
badge_meta = tk.Label(header_content, text="", font=FONT_SMALL_BOLD, fg=ORANGE_PRIMARY,
                      bg=ORANGE_TINT, padx=10, pady=4, relief="flat", highlightthickness=1,
                      highlightbackground=ORANGE_LINE)

# Main Two-Column Layout Workspace
workspace = tk.Frame(root, bg=BG_MAIN)
workspace.pack(fill="both", expand=True, padx=16, pady=12)

# Left Column (Controls & Text Editor)
left_col = tk.Frame(workspace, bg=BG_MAIN, width=440)
left_col.pack(side="left", fill="y", padx=(0, 10))
left_col.pack_propagate(False)

# Card 1: Text Input Panel
editor_card = tk.Frame(left_col, bg=BG_CARD, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
editor_card.pack(fill="x", pady=(0, 10))

editor_head = tk.Frame(editor_card, bg=BG_CARD)
editor_head.pack(fill="x", padx=14, pady=(12, 6))

editor_title = tk.Label(editor_head, text="Document Content", font=FONT_HEADING, fg=TEXT_MAIN, bg=BG_CARD)
editor_title.pack(side="left")

# Helper buttons: Sample & Clear
btn_clear = tk.Button(
    editor_head, text="Clear", command=clear_text, font=FONT_SMALL,
    bg="#F8FAFC", fg=TEXT_MUTED, activebackground="#E2E8F0",
    relief="flat", bd=0, cursor="hand2", padx=8, pady=2
)
btn_clear.pack(side="right", padx=(4, 0))

btn_sample = tk.Button(
    editor_head, text="Insert Sample", command=insert_sample, font=FONT_SMALL,
    bg=ORANGE_TINT, fg=ORANGE_PRIMARY, activebackground="#FED7AA",
    relief="flat", bd=0, cursor="hand2", padx=8, pady=2
)
btn_sample.pack(side="right")

# Text Entry Area with Subtle Inset Border
text_frame = tk.Frame(editor_card, bg="#FFFFFF", bd=0, highlightthickness=1, highlightbackground="#CBD5E1")
text_frame.pack(fill="both", expand=True, padx=14, pady=8)

box = tk.Text(
    text_frame,
    font=FONT_EDITOR,
    fg=TEXT_MAIN,
    bg="#FFFFFF",
    insertbackground=ORANGE_PRIMARY,
    selectbackground="#FFEDD5",
    selectforeground=TEXT_MAIN,
    wrap="word",
    height=9,
    bd=0,
    padx=10,
    pady=10,
    relief="flat"
)
box.pack(side="left", fill="both", expand=True)

scroll = tk.Scrollbar(text_frame, command=box.yview, relief="flat", width=12)
scroll.pack(side="right", fill="y")
box.configure(yscrollcommand=scroll.set)
box.bind("<KeyRelease>", update_word_count)

# Bottom text stats row
stats_row = tk.Frame(editor_card, bg=BG_CARD)
stats_row.pack(fill="x", padx=14, pady=(0, 10))

stats_label = tk.Label(stats_row, text="0 words  •  0 characters", font=FONT_SMALL, fg=TEXT_MUTED, bg=BG_CARD)
stats_label.pack(side="left")

# Card 2: Options & Style Controls
options_card = tk.Frame(left_col, bg=BG_CARD, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
options_card.pack(fill="x", pady=(0, 10))

options_head = tk.Frame(options_card, bg=BG_CARD)
options_head.pack(fill="x", padx=14, pady=(12, 6))

options_title = tk.Label(options_head, text="Paper & Style Settings", font=FONT_HEADING, fg=TEXT_MAIN, bg=BG_CARD)
options_title.pack(side="left")

options_body = tk.Frame(options_card, bg=BG_CARD)
options_body.pack(fill="x", padx=14, pady=(4, 12))

ruled = tk.BooleanVar(value=True)
chk_ruled = tk.Checkbutton(
    options_body,
    text="Include notebook ruled lines & red margin",
    variable=ruled,
    font=FONT_BODY,
    fg=TEXT_MAIN,
    bg=BG_CARD,
    activebackground=BG_CARD,
    selectcolor=BG_CARD,
    cursor="hand2"
)
chk_ruled.pack(anchor="w", pady=4)

info_lbl = tk.Label(
    options_body,
    text="✓ High-resolution synthesis (1720×2470 px)\n✓ Natural human line variations & jitter\n✓ Realistic dark navy ink chemistry",
    font=FONT_SMALL,
    fg=TEXT_MUTED,
    bg=BG_CARD,
    justify="left"
)
info_lbl.pack(anchor="w", pady=(4, 2))

# Card 3: Action Buttons (Bright Orange Heroes)
actions_card = tk.Frame(left_col, bg=BG_CARD, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
actions_card.pack(fill="x")

actions_inner = tk.Frame(actions_card, bg=BG_CARD)
actions_inner.pack(fill="x", padx=14, pady=14)

# Hero Primary Button - Electric Bright Orange
btn_generate = make_flat_button(
    actions_inner,
    text="⚡ Generate Handwriting",
    command=generate,
    bg=ORANGE_PRIMARY,
    hover_bg=ORANGE_HOVER,
    active_bg=ORANGE_ACTIVE,
    font=("Segoe UI", 11, "bold"),
    pady=12
)
btn_generate.pack(fill="x", pady=(0, 8))

# Secondary Button - Warm Amber Orange
btn_save = make_flat_button(
    actions_inner,
    text="💾 Save High-Res Image",
    command=save,
    bg=ORANGE_SEC,
    hover_bg=ORANGE_SEC_HOVER,
    active_bg=ORANGE_SEC_ACTIVE,
    font=("Segoe UI", 10, "bold"),
    pady=10
)
btn_save.pack(fill="x")

# Right Column (Interactive Large Preview Card)
right_col = tk.Frame(workspace, bg=BG_MAIN)
right_col.pack(side="right", fill="both", expand=True)

preview_card = tk.Frame(right_col, bg=BG_CARD, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
preview_card.pack(fill="both", expand=True)

preview_top = tk.Frame(preview_card, bg=BG_CARD, height=44)
preview_top.pack(fill="x", padx=16, pady=8)
preview_top.pack_propagate(False)

preview_head_lbl = tk.Label(preview_top, text="Page Live Preview", font=FONT_HEADING, fg=TEXT_MAIN, bg=BG_CARD)
preview_head_lbl.pack(side="left")

preview_hint = tk.Label(preview_top, text="Automatic fit-to-window scaling", font=FONT_SMALL, fg=TEXT_MUTED, bg=BG_CARD)
preview_hint.pack(side="right")

# Inner Canvas / Paper Container
preview_container = tk.Frame(preview_card, bg="#E2E8F0", bd=0, highlightthickness=1, highlightbackground="#CBD5E1")
preview_container.pack(fill="both", expand=True, padx=16, pady=(0, 16))
preview_container.bind("<Configure>", on_preview_resize)

# Empty State Frame (before generation)
empty_frame = tk.Frame(preview_container, bg="#E2E8F0")
empty_frame.place(relx=0.5, rely=0.5, anchor="center")

empty_icon = tk.Label(empty_frame, text="📄", font=("Segoe UI Emoji", 42), fg=TEXT_LIGHT, bg="#E2E8F0")
empty_icon.pack()

empty_title = tk.Label(empty_frame, text="No Document Generated Yet", font=FONT_TITLE, fg=TEXT_MUTED, bg="#E2E8F0")
empty_title.pack(pady=(6, 2))

empty_desc = tk.Label(
    empty_frame,
    text="Type your text in the document editor on the left\nand click '⚡ Generate Handwriting' to preview your page.",
    font=FONT_SMALL,
    fg=TEXT_LIGHT,
    bg="#E2E8F0",
    justify="center"
)
empty_desc.pack()

# Actual Preview Label (holds the rendered image)
preview_label = tk.Label(preview_container, bg="#E2E8F0", bd=0)

# Bottom Status Footer Bar
footer_bar = tk.Frame(root, bg=BG_CARD, height=32, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
footer_bar.pack(side="bottom", fill="x")
footer_bar.pack_propagate(False)

status_var = tk.StringVar(value="Ready. Type your text or click 'Insert Sample' to begin.")
status_label = tk.Label(footer_bar, textvariable=status_var, font=FONT_SMALL, fg=TEXT_MUTED, bg=BG_CARD)
status_label.pack(side="left", padx=16, pady=4)

# Pre-populate sample text so the user immediately sees a ready state
insert_sample()

if __name__ == "__main__":
    root.mainloop()
