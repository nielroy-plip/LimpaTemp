import os
import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox


# ========================
# CONFIGURAÇÕES DE PASTA
# ========================

WINDOWS_TEMP = r"C:\Windows\Temp"
USER_TEMP = os.getenv("TEMP")
PICTURES = os.path.join(os.path.expanduser("~"), "Pictures")

# ========================
# DADOS GLOBAIS
# ========================

files_by_folder = {
    "Windows Temp": [],
    "User Temp": [],
    "Pictures": []
}

trees = {}
progress_var = 0

# ========================
# UTILIDADES
# ========================

def log(msg):
    log_box.insert(tk.END, msg + "\n")
    log_box.see(tk.END)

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
        days = int(entry_days.get())
    except:
        days = None

    files_by_folder["Pictures"] = scan_folder(PICTURES, days)

    render_all()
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

def execute_cleanup():
    if not messagebox.askyesno("Confirmar", "Deseja realmente remover os arquivos selecionados?"):
        return

    threading.Thread(target=cleanup_thread).start()

def cleanup_thread():
    total = sum(
        1 for v in files_by_folder.values() for f in v if f["checked"]
    )
    removed = 0

    progress["value"] = 0

    for folder in files_by_folder:
        for f in files_by_folder[folder]:
            if f["checked"]:
                try:
                    os.remove(f["path"])
                    removed += 1
                except:
                    pass

                progress["value"] = (removed / total) * 100
                root.update_idletasks()

    log(f"Removidos: {removed} arquivos.")
    messagebox.showinfo("Concluído", f"Limpeza concluída. \nArquivos removidos: {removed}")

# ========================
# INTERFACE GRÁFICA
# ========================

root = tk.Tk()
root.title("CleanSweep")
root.geometry("800x600")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

for folder in files_by_folder:
    frame = ttk.Frame(notebook)
    notebook.add(frame, text=folder)

    tree = ttk.Treeview(frame, columns=("size"), show="tree headings")
    tree.heading("#0", text="Arquivo")
    tree.heading("size", text="Tamanho (KB)")
    tree.pack(fill="both", expand=True)

    tree.bind("<Double-1>", lambda e, f=folder: toggle_item(e, f))

    trees[folder] = tree

controls = ttk.Frame(root)
controls.pack(fill="x", pady=5)

ttk.Label(controls, text="Dias (Pictures):").pack(side="left", padx=5)
entry_days = ttk.Entry(controls, width=5)
entry_days.pack(side="left")

ttk.Button(controls, text="Escanear", command=scan_all).pack(side="left", padx=5)
ttk.Button(controls, text="Simular", command=simulate).pack(side="left", padx=5)
ttk.Button(controls, text="Executar", command=execute_cleanup).pack(side="left", padx=5)

ttk.Button(controls, text="Marcar todos",
           command=lambda: set_all(notebook.tab(notebook.select(), "text"), True)).pack(side="left", padx=5)

ttk.Button(controls, text="Desmarcar todos",
           command=lambda: set_all(notebook.tab(notebook.select(), "text"), False)).pack(side="left", padx=5)

progress = ttk.Progressbar(root, length=400)
progress.pack(pady=5)

status = ttk.Frame(root)
status.pack(fill="x")

lbl_total = ttk.Label(status, text="Encontrados: 0")
lbl_total.pack(side="left", padx=10)

lbl_selected = ttk.Label(status, text="Selecionados: 0")
lbl_selected.pack(side="left")

log_box = tk.Text(root, height=6)
log_box.pack(fill="both", expand=False)

root.mainloop()