import os
import sys
import time
import threading
import json
from typing import Self
import customtkinter as ctk
from tkinter import messagebox
from PIL import Image, ImageTk
# ========================
# TEMA E TIPOGRAFIA
# ========================
def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.abspath(relative_path)


# ========================
# CONFIGURAÇÕES DE PASTA
# ========================

WINDOWS_TEMP = r"C:\Windows\Temp"
USER_TEMP = os.getenv("TEMP")
PICTURES = os.path.join(os.path.expanduser("~"), "Pictures")

# ========================
# TEMA E TIPOGRAFIA
# ========================
ctk.set_appearance_mode("System")  # "Light", "Dark", "System"
ctk.set_default_color_theme("blue")


# ========================
# DADOS GLOBAIS
# ========================

CONFIG_FILE = "config.json"

files_by_folder = {
    "Windows Temp": [],
    "User Temp": [],
    "Pictures": []
}

trees = {}
progress_var = 0

# ========================
# CONFIGURAÇÃO AUTOMÁTICA
# ========================

default_config = {
    "auto_cleanup_enabled": False,
    "auto_cleanup_interval": 24  # em horas
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except:
            pass
    return default_config.copy()

def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(cfg, f)
    except:
        pass

config = load_config()
auto_cleanup_timer = None

# ========================
# UTILIDADES
# ========================

def log(msg):
    log_box.configure(state="normal")
    log_box.insert("end", msg + "\n")
    log_box.see("end")
    log_box.configure(state="disabled")

def format_kb(size):
    return round(size / 1024, 2)

# ========================
# SCAN DE ARQUIVOS
# ========================

def scan_folder(base_path, days_limit=None):
    result = []
    now = time.time()

    for root, _, files in os.walk(base_path):
        for file in files:
            full_path = os.path.join(root, file)
            try:
                stat= os.stat(full_path)

                if days_limit:
                    age_days = (now - stat.st_mtime) / 86400
                    if age_days < days_limit:
                        continue

                result.append({
                    "path": full_path,
                    "name": file,
                    "size": stat.st_size,
                    "checked": True              
                })
            except:
                pass

    return result

def scan_all():
    log("Escaneando arquivos...")
    files_by_folder["Windows Temp"] = scan_folder(WINDOWS_TEMP)
    files_by_folder["User Temp"] = scan_folder(USER_TEMP)

    try:
        days = get_entry_days()
    except:
        days = None

    files_by_folder["Pictures"] = scan_folder(PICTURES, days)

    # Debug: log quantidade de arquivos encontrados
    for folder in files_by_folder:
        log(f"[{folder}] encontrados: {len(files_by_folder[folder])}")

    render_all()
    app.update()
    update_counters()
    log("Scan concluído.")

# ========================
# INTERFACE LISTA
# ========================

def render_tree(folder):
    tree = trees[folder]
    tree.delete(*tree.get_children())

    for idx, f in enumerate(files_by_folder[folder]):
        prefix = "✔" if f["checked"] else "✖"
        tree.insert(
            "",
            "end",
            iid=str(idx),
            text=f"{prefix} {f['name']}",
            values=(format_kb(f["size"]),)
        )

def render_all():
    for folder in files_by_folder:
        render_tree(folder)

def toggle_item(event,folder):
    tree = trees[folder]
    selected = tree.focus()
    if not selected:
        return

    index = int(selected)
    files_by_folder[folder][index]["checked"] = not files_by_folder[folder][index]["checked"]
    render_tree(folder)
    update_counters()

# ========================
# SELEÇÃO
# ========================

def set_all(folder, value):
    for f in files_by_folder[folder]:
        f["checked"] = value
    render_tree(folder)
    update_counters()

# ========================
# CONTADORES
# ========================

def update_counters():
    total = sum(len(v) for v in files_by_folder.values())
    selected = sum(
        1 for v in files_by_folder.values() for f in v if f["checked"]
    )

    lbl_total.config(text=f"Encontrados: {total}")
    lbl_selected.config(text=f"Selecionados: {selected}")

# ========================
# SIMULAÇÃO
# ========================

def simulate():
    count = sum(
        1 for v in files_by_folder.values() for f in v if f["checked"]
    )
    messagebox.showinfo("Simulação", f"{count} arquivos seriam removidos.")
    log(f"Simulação: {count} arquivos.")


# ========================
# EXECUÇÃO REAL
# ========================


def execute_cleanup(confirm=True):
    if confirm:
        if not messagebox.askyesno("Confirmar", "Deseja realmente remover os arquivos selecionados?"):
            return
    selected_tab = self.tabs.get()
    threading.Thread(target=cleanup_thread, args=(selected_tab,)).start()


def cleanup_thread(selected_folder):
    total = sum(1 for f in files_by_folder.get(selected_folder, []) if f["checked"])
    removed = 0
    space_freed = 0
    new_list = []
    for f in files_by_folder.get(selected_folder, []):
        if f["checked"]:
            try:
                os.remove(f["path"])
                removed += 1
                space_freed += f["size"]
            except:
                new_list.append(f)
            try:
                app.progress.set((removed / total) if total else 0)
                app.update_idletasks()
            except:
                pass
        else:
            new_list.append(f)
    files_by_folder[selected_folder] = new_list

    render_all()
    update_counters()
    log(f"Removidos: {removed} arquivos. Espaço liberado: {format_kb(space_freed)} KB")
    try:
        messagebox.showinfo("Concluído", f"Limpeza concluída. \nArquivos removidos: {removed}\nEspaço liberado: {format_kb(space_freed)} KB")
    except:
        pass

    # Atualizar painel de espaço liberado
    try:
        app.lbl_freed.configure(text=f"Espaço liberado: {format_kb(space_freed)} KB")
    except:
        pass

# ========================
# LIMPEZA AUTOMÁTICA
# ========================

def auto_cleanup():
    log("[Automático] Iniciando limpeza automática das pastas Temp...")
    # Escanear apenas Temp e User Temp
    files_by_folder["Windows Temp"] = scan_folder(WINDOWS_TEMP)
    files_by_folder["User Temp"] = scan_folder(USER_TEMP)
    render_tree("Windows Temp")
    render_tree("User Temp")
    update_counters()
    # Executar limpeza sem confirmação
    execute_cleanup(confirm=False)
    self.update_auto_status()
    from datetime import datetime
    self.last_auto_cleanup = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    self.update_auto_status()
    log("[Automático] Limpeza automática concluída.")
    schedule_next_auto_cleanup()

def schedule_next_auto_cleanup():
    global auto_cleanup_timer
    if config.get("auto_cleanup_enabled"):
        interval = config.get("auto_cleanup_interval", 24)
        # Converter horas para segundos
        seconds = max(1, int(interval) * 3600)
        auto_cleanup_timer = threading.Timer(seconds, auto_cleanup)
        auto_cleanup_timer.daemon = True
        auto_cleanup_timer.start()
    else:
        if auto_cleanup_timer:
            auto_cleanup_timer.cancel()
            auto_cleanup_timer = None

# ========================
# INTERFACE GRÁFICA
# ========================




# ========== SPLASH SCREEN ==========
def show_splash():
    splash = ctk.CTk()
    splash.overrideredirect(True)
    splash.geometry("400x300+600+300")
    try:
        img = Image.open(resource_path("splash.png"))
        img = img.resize((200, 200))
        splash_img = ImageTk.PhotoImage(img)
        lbl_img = ctk.CTkLabel(splash, image=splash_img, text="")
        lbl_img.image = splash_img
        lbl_img.pack(pady=20)
    except:
        ctk.CTkLabel(splash, text="LimpaTemp", font=("Segoe UI", 32, "bold")).pack(pady=60)
    ctk.CTkLabel(splash, text="Carregando...", font=("Segoe UI", 18)).pack(pady=10)
    splash.after(1800, splash.destroy)
    splash.update()
    splash.mainloop()

show_splash()

# ========== NOVA INTERFACE MODERNA ==========

class MinimalApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.last_auto_cleanup = None
        self.title("CleanSweep")
        self.geometry("900x650")
        self.minsize(800, 600)
        try:
            self.iconbitmap(resource_path("icone_app.ico"))
        except Exception as e:
            print(f"Aviso: não foi possível definir o ícone: {e}")

        # Top bar com título e tema
        topbar = ctk.CTkFrame(self, fg_color=("#f8f8fa", "#23272e"), height=60)
        topbar.pack(fill="x", side="top")
        ctk.CTkLabel(topbar, text="CleanSweep", font=("Segoe UI", 28, "bold")).pack(side="left", padx=30, pady=10)

        # Botão de alternância de tema
        self.theme_mode = ctk.StringVar(value="System")
        theme_btn = ctk.CTkSegmentedButton(topbar, values=["Claro", "Escuro", "Auto"],
            command=self.change_theme, variable=self.theme_mode)
        theme_btn.pack(side="right", padx=30)

        # Painel de resumo
        self.summary = ctk.CTkFrame(self, fg_color=("#f4f6fa", "#23272e"), height=80)
        self.summary.pack(fill="x", padx=20, pady=(10, 0))
        self.lbl_total = ctk.CTkLabel(self.summary, text="Encontrados: 0", font=("Segoe UI", 16))
        self.lbl_total.pack(side="left", padx=20)
        self.lbl_selected = ctk.CTkLabel(self.summary, text="Selecionados: 0", font=("Segoe UI", 16))
        self.lbl_selected.pack(side="left", padx=20)
        self.lbl_freed = ctk.CTkLabel(self.summary, text="Espaço liberado: 0 KB", font=("Segoe UI", 16))
        self.lbl_freed.pack(side="left", padx=20)

        # Notebook minimalista
        self.tabs = ctk.CTkTabview(self, segmented_button_fg_color=("#e0e6f0", "#23272e"))
        self.tabs.pack(fill="both", expand=True, padx=20, pady=10)

        # Abas principais
        for folder in files_by_folder:
            tab = self.tabs.add(folder)
            tree = ctk.CTkTextbox(tab, font=("Segoe UI", 13), height=350, width=700, state="disabled")
            tree.pack(fill="both", expand=True, padx=10, pady=10)
            trees[folder] = tree

        # Aba de configurações
        tab_config = self.tabs.add("Configurações")
        ctk.CTkLabel(tab_config, text="Limpeza automática das pastas Temp e %TEMP%:", font=("Segoe UI", 15)).pack(anchor="w", pady=(10, 2), padx=10)
        self.auto_var = ctk.BooleanVar(value=config.get("auto_cleanup_enabled", False))
        ctk.CTkCheckBox(tab_config, text="Ativar limpeza automática", variable=self.auto_var).pack(anchor="w", padx=20)
        ctk.CTkLabel(tab_config, text="Intervalo entre limpezas (horas):", font=("Segoe UI", 13)).pack(anchor="w", pady=(10, 2), padx=10)
        self.interval_var = ctk.StringVar(value=str(config.get("auto_cleanup_interval", 24)))
        ctk.CTkEntry(tab_config, textvariable=self.interval_var, width=60).pack(anchor="w", padx=20)
        self.btn_save = ctk.CTkButton(tab_config, text="Salvar configurações", command=self.save_settings)
        self.btn_save.pack(anchor="w", pady=10, padx=20)
        self.btn_save.configure(state="normal")
        self.btn_save.bind("<Enter>", lambda e: self.btn_save.configure(fg_color=("#60a5fa", "#2d3748")))
        self.btn_save.bind("<Leave>", lambda e: self.btn_save.configure(fg_color=("#3b82f6", "#23272e")))
        self.lbl_auto_status = ctk.CTkLabel(tab_config, text="Status: ---", font=("Segoe UI", 12, "italic"))
        self.lbl_auto_status.pack(anchor="w", padx=20, pady=(10, 2))
        self.lbl_auto_last = ctk.CTkLabel(tab_config, text="Última execução: ---", font=("Segoe UI", 12, "italic"))
        self.lbl_auto_last.pack(anchor="w", padx=20, pady=(0, 10))

        # Barra de botões principal
        btnbar = ctk.CTkFrame(self, fg_color=("#f8f8fa", "#23272e"), height=60)
        btnbar.pack(fill="x", padx=20, pady=(0, 10))

        # Criação do campo Dias (Pictures), mas não empacota inicialmente
        self.label_days = ctk.CTkLabel(btnbar, text="Dias (Pictures):")
        self.entry_days = ctk.CTkEntry(btnbar, width=50)

        # Botões principais (criados e empacotados apenas uma vez)
        self.btn_scan = ctk.CTkButton(btnbar, text="🔍 Escanear", command=scan_all)
        self.btn_scan.pack(side="left", padx=10)
        self.btn_scan.configure(state="normal")
        self.btn_scan.bind("<Enter>", lambda e: self.btn_scan.configure(fg_color=("#60a5fa", "#2d3748")))
        self.btn_scan.bind("<Leave>", lambda e: self.btn_scan.configure(fg_color=("#3b82f6", "#23272e")))

        self.btn_sim = ctk.CTkButton(btnbar, text="🧪 Simular", command=simulate)
        self.btn_sim.pack(side="left", padx=10)
        self.btn_sim.configure(state="normal")
        self.btn_sim.bind("<Enter>", lambda e: self.btn_sim.configure(fg_color=("#60a5fa", "#2d3748")))
        self.btn_sim.bind("<Leave>", lambda e: self.btn_sim.configure(fg_color=("#3b82f6", "#23272e")))

        self.btn_exec = ctk.CTkButton(btnbar, text="🧹 Executar", command=execute_cleanup)
        self.btn_exec.pack(side="left", padx=10)
        self.btn_exec.configure(state="normal")
        self.btn_exec.bind("<Enter>", lambda e: self.btn_exec.configure(fg_color=("#60a5fa", "#2d3748")))
        self.btn_exec.bind("<Leave>", lambda e: self.btn_exec.configure(fg_color=("#3b82f6", "#23272e")))

        self.btn_mark = ctk.CTkButton(btnbar, text="✔ Marcar todos", command=lambda: set_all(self.tabs.get(), True))
        self.btn_mark.pack(side="left", padx=10)
        self.btn_mark.configure(state="normal")
        self.btn_mark.bind("<Enter>", lambda e: self.btn_mark.configure(fg_color=("#60a5fa", "#2d3748")))
        self.btn_mark.bind("<Leave>", lambda e: self.btn_mark.configure(fg_color=("#3b82f6", "#23272e")))

        self.btn_unmark = ctk.CTkButton(btnbar, text="✖ Desmarcar todos", command=lambda: set_all(self.tabs.get(), False))
        self.btn_unmark.pack(side="left", padx=10)
        self.btn_unmark.configure(state="normal")
        self.btn_unmark.bind("<Enter>", lambda e: self.btn_unmark.configure(fg_color=("#60a5fa", "#2d3748")))
        self.btn_unmark.bind("<Leave>", lambda e: self.btn_unmark.configure(fg_color=("#3b82f6", "#23272e")))

        # Função para mostrar/esconder apenas o campo Dias
        def update_days_visibility():
            if self.tabs.get() == "Pictures":
                self.label_days.pack(side="left", padx=5)
                self.entry_days.pack(side="left")
            else:
                self.label_days.pack_forget()
                self.entry_days.pack_forget()

        self.tabs.configure(command=update_days_visibility)
        update_days_visibility()


        # Todos os botões agora têm efeito hover e estão habilitados
        # Barra de progresso
        self.progress = ctk.CTkProgressBar(self, width=400)
        self.progress.pack(fill="x", padx=60, pady=5, expand=True)
        self.progress.set(0)

        # Log minimalista
        global log_box
        log_box = ctk.CTkTextbox(self, height=80, font=("Consolas", 11), state="disabled")
        log_box.pack(fill="x", padx=20, pady=(0, 10))

        # Inicializar interface
        self.update_counters()
        self.update_auto_status()
        if config.get("auto_cleanup_enabled"):
            schedule_next_auto_cleanup()

    def animate_progress(self, value):
    # Anima suavemente a barra de progresso até o valor desejado
        current = self.progress.get()
        steps = 20
        delta = (value - current) / steps
        for i in range(steps):
            self.progress.set(current + delta * (i+1))
            self.update_idletasks()
            time.sleep(0.01)

    def update_auto_status(self):
        if config.get("auto_cleanup_enabled"):
            self.lbl_auto_status.configure(text="Status: Ativado")
        else:
            self.lbl_auto_status.configure(text="Status: Desativado")
        if self.last_auto_cleanup:
            self.lbl_auto_last.configure(text=f"Última execução: {self.last_auto_cleanup}")
        else:
            self.lbl_auto_last.configure(text="Última execução: ---")

    def change_theme(self, mode):
        if mode == "Claro":
            ctk.set_appearance_mode("Light")
        elif mode == "Escuro":
            ctk.set_appearance_mode("Dark")
        else:
            ctk.set_appearance_mode("System")

    def save_settings(self):
        try:
            interval = int(self.interval_var.get())
            if interval < 1:
                raise ValueError
        except:
            messagebox.showerror("Erro", "Intervalo inválido. Use um número inteiro maior que zero.")
            return
            self.update_auto_status()  # Atualiza status imediatamente ao clicar
            config["auto_cleanup_enabled"] = self.auto_var.get()
        config["auto_cleanup_interval"] = interval
        save_config(config)
        schedule_next_auto_cleanup()
        messagebox.showinfo("Configurações", "Configurações salvas com sucesso!")

    def update_counters(self):
        total = sum(len(v) for v in files_by_folder.values())
        selected = sum(1 for v in files_by_folder.values() for f in v if f["checked"])
        freed = sum(f["size"] for v in files_by_folder.values() for f in v if not f["checked"])
        self.lbl_total.configure(text=f"Encontrados: {total}")
        self.lbl_selected.configure(text=f"Selecionados: {selected}")
        self.lbl_freed.configure(text=f"Espaço liberado: {format_kb(freed)} KB")


# Substituir widgets globais por métodos da classe
def update_counters():
    app.update_counters()

def render_tree(folder):
    tree = trees[folder]
    tree.configure(state="normal")
    tree.delete("1.0", "end")
    lines = []
    for idx, f in enumerate(files_by_folder[folder]):
        prefix = "✔" if f["checked"] else "✖"
        lines.append(f"{prefix} {f['name']}  [{format_kb(f['size'])} KB]")
    tree.insert("end", "\n".join(lines))
    tree.configure(state="disabled")

def render_all():
    for folder in files_by_folder:
        render_tree(folder)

def get_entry_days():
    try:
        return int(app.entry_days.get())
    except:
        return None

# Inicializar app
app = MinimalApp()
app.mainloop()