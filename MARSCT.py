import tkinter as tk

from tkinter import ttk
import json
import re
from tkinter import filedialog, messagebox

root=tk.Tk()
root.config(bg="#212121")


buttonframe= tk.Frame(root,bg="#212121")
buttonframe.grid(column=0,row=4)


progress = ttk.Progressbar(
    root,
    orient="horizontal",
    mode="indeterminate"
)
progress.grid(row=7, column=0, sticky="ew", padx=5, pady=5)
progress_label = tk.Label(
    root,
    text="Ready",
    bg="#212121",
    fg="white"
)
progress_label.grid(row=8, column=0, sticky="w", padx=5)

def GetSelectedMods():
    return [
        widget.modid
        for widget in entries.winfo_children()
        if isinstance(widget, ModEntry)
        and widget.selected.get()
    ]

def FilterMods():
    query = search_var.get().strip()

    for widget in entries.winfo_children():
        if not isinstance(widget, ModEntry):
            continue

        widget.update_highlight(query)

        if widget.matches(query):
            widget.grid()
        else:
            widget.grid_remove()

    canvas.configure(scrollregion=canvas.bbox("all"))

search_var = tk.StringVar()

searchbar = tk.Entry(
    root,
    textvariable=search_var,
    bg="#303030",
    fg="white",
    insertbackground="white"
)
searchbar.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

searchbar.insert(0, "")
searchbar.bind("<KeyRelease>", lambda event: FilterMods())

# Container for the scrollable list
container = tk.Frame(root,bg="#212121")
container.grid(row=1, column=0, sticky="nsew")

# Canvas provides scrolling
canvas = tk.Canvas(container, height=400,bg="#212121")
canvas.grid(row=1, column=0, sticky="nsew")

# Scrollbar
scrollbar = tk.Scrollbar(
    container,
    orient="vertical",
    command=canvas.yview,bg="#212121"
)
scrollbar.grid(row=1, column=1, sticky="ns")

canvas.configure(yscrollcommand=scrollbar.set)

# Frame that holds the mod entries
entries = tk.Frame(canvas)

window = canvas.create_window(
    (0, 0),
    window=entries,
    anchor="nw"
)

def on_mousewheel(event):
    canvas.yview_scroll(
        int(-event.delta / 120),
        "units"
    )

canvas.bind_all("<MouseWheel>", on_mousewheel)

# Update scrollable area when entries change
def update_scroll_region(event=None):
    canvas.configure(scrollregion=canvas.bbox("all"))

entries.bind("<Configure>", update_scroll_region)

# Make inner frame match canvas width
def resize_entries(event):
    canvas.itemconfigure(window, width=event.width)

canvas.bind("<Configure>", resize_entries)

# Allow the container and canvas to expand
container.grid_rowconfigure(0, weight=1)
container.grid_columnconfigure(0, weight=1)

root.grid_rowconfigure(0, weight=1)
root.grid_columnconfigure(0, weight=1)

modid=tk.Text(root,height=1,width=50, bg="#212121",fg="White")
modid.grid(column=0,row=2)

modlist=[]
loaded_mods = []


# ==============================
# UNDO / REDO SYSTEM
# ==============================

undo_stack = []
redo_stack = []

MAX_HISTORY = 50



def SaveHistory():
    global undo_stack, redo_stack

    # Save both root IDs and currently displayed mods
    undo_stack.append((
        modlist.copy(),
        loaded_mods.copy()
    ))

    if len(undo_stack) > MAX_HISTORY:
        undo_stack.pop(0)

    redo_stack.clear()
    UpdateHistoryButtons()


def RestoreState(state):
    global loaded_mods

    mod_ids, mods = state

    modlist[:] = mod_ids
    loaded_mods = mods.copy()

    DisplayMods()
    UpdateHistoryButtons()


def Undo():
    if not undo_stack:
        return

    redo_stack.append((
        modlist.copy(),
        loaded_mods.copy()
    ))

    state = undo_stack.pop()
    RestoreState(state)

    progress_label.config(text="Undo successful")


def DisplayMods():
    for widget in entries.winfo_children():
        widget.destroy()

    for row, v in enumerate(loaded_mods):
        if v is None:
            continue

        ModEntry(
            entries,
            v.modId,
            v.name,
            v.size,
            v.ver,
            RemoveMod,
            row
        )

    FilterMods()
    canvas.configure(scrollregion=canvas.bbox("all"))


def Refreshlist():
    global loaded_mods

    loaded_mods = getmodlist(modlist)
    DisplayMods()


def Redo():
    if not redo_stack:
        return

    undo_stack.append((
        modlist.copy(),
        loaded_mods.copy()
    ))

    state = redo_stack.pop()
    RestoreState(state)

    progress_label.config(text="Redo successful")



def UpdateHistoryButtons():
    if undo_button.winfo_exists():
        undo_button.config(
            state="normal" if undo_stack else "disabled"
        )

    if redo_button.winfo_exists():
        redo_button.config(
            state="normal" if redo_stack else "disabled"
        )



def RemoveSelected():
    selected = GetSelectedMods()

    if not selected:
        return

    SaveHistory()

    for mod_id in selected:
        if mod_id in modlist:
            modlist.remove(mod_id)

    global loaded_mods
    loaded_mods = [
        mod for mod in loaded_mods
        if mod.modId not in selected
    ]

    for widget in entries.winfo_children():
        if isinstance(widget, ModEntry):
            if widget.modid in selected:
                widget.destroy()

    canvas.configure(scrollregion=canvas.bbox("all"))


def Refreshlist():
    global loaded_mods

    for widget in entries.winfo_children():
        widget.destroy()

    newlist = getmodlist(modlist)
    loaded_mods = newlist

    for row, v in enumerate(newlist):
        if v is None:
            continue

        ModEntry(
            entries,
            v.modId,
            v.name,
            v.size,
            v.ver,
            lambda mod=v: RemoveMod(mod),
            row
        )

    FilterMods()
    canvas.configure(scrollregion=canvas.bbox("all"))

def ImportModList():
    import_window = tk.Toplevel(root)
    import_window.title("Import Mod List")
    import_window.geometry("700x500")
    import_window.config(bg="#212121")

    tk.Label(
        import_window,
        text="Paste your mod list below:",
        bg="#212121",
        fg="white"
    ).pack(anchor="w", padx=10, pady=5)

    text_box = tk.Text(
        import_window,
        bg="#303030",
        fg="white",
        insertbackground="white",
        wrap="none"
    )
    text_box.pack(fill="both", expand=True, padx=10, pady=5)

    def import_pasted_mods():
        raw = text_box.get("1.0", "end-1c").strip()

        if not raw:
            messagebox.showwarning(
                "Import Mod List",
                "Paste a mod list first."
            )
            return

        try:
            # Accept a list with or without surrounding brackets.
            raw = raw.strip()

            if not raw.startswith("["):
                raw = "[" + raw

            if not raw.endswith("]"):
                raw = raw + "]"

            # Fix missing commas between adjacent objects
            raw = re.sub(r'}\s*{', '},\n{', raw)

            # Remove trailing commas
            raw = re.sub(r',\s*]', ']', raw)

            data = json.loads(raw)

            if not isinstance(data, list):
                raise ValueError("Expected a list of mod objects.")

            imported_ids = []

            for mod in data:
                if not isinstance(mod, dict):
                    continue

                mod_id = mod.get("modId") or mod.get("modID")

                if isinstance(mod_id, str):
                    mod_id = mod_id.strip()

                    if mod_id and mod_id not in imported_ids:
                        imported_ids.append(mod_id)

            if not imported_ids:
                messagebox.showwarning(
                    "Import Mod List",
                    "No valid mod IDs were found."
                )
                return

        except (json.JSONDecodeError, ValueError) as e:
            messagebox.showerror(
                "Import Error",
                f"Could not parse the pasted list:\n{e}"
            )
            return

        # Save previous state before importing
        if imported_ids != modlist:
            SaveHistory()

        # Replace the manually entered mod IDs
        modlist[:] = imported_ids
        import_window.destroy()

        progress_label.config(text="Importing mods...")
        progress.start(10)
        getmodidbutt.config(state="disabled")
        import_button.config(state="disabled")

        try:
            Refreshlist()
        finally:
            progress.stop()
            progress_label.config(text="Ready")
            getmodidbutt.config(state="normal")
            import_button.config(state="normal")

    tk.Button(
        import_window,
        text="Import and Recompile",
        command=import_pasted_mods,
        bg="#303030",
        fg="white"
    ).pack(pady=8)

import json

def ExportMods():
    output = []

    for mod in loaded_mods:
        output.append({
            "modId": str(mod.modId),
            "name": mod.name,
            "version": mod.ver,
            "size": mod.size
        })

    result = "[\n" + ",\n".join(
    "    " + json.dumps(mod)
    for mod in output
) + "\n]"

    # Open a window containing the generated list
    export_window = tk.Toplevel(root)
    export_window.title("Export Mod List")
    export_window.geometry("700x500")
    export_window.config(bg="#212121")

    text_box = tk.Text(
        export_window,
        bg="#303030",
        fg="white",
        insertbackground="white",
        wrap="none"
    )
    text_box.pack(fill="both", expand=True, padx=5, pady=5)
    text_box.insert("1.0", result)

    tk.Button(
        export_window,
        text="Copy to Clipboard",
        command=lambda: (
            root.clipboard_clear(),
            root.clipboard_append(text_box.get("1.0", "end-1c"))
        ),
        bg="#303030",
        fg="white"
    ).pack(pady=5)

def ExportModsName():
    output = []

    for mod in loaded_mods:
        output.append(
            f"{mod.name} {mod.ver}"
        )
    output.sort()

    result = "\n".join(output)

    # Open a window containing the generated list
    export_window = tk.Toplevel(root)
    export_window.title("Export Mod List")
    export_window.geometry("700x500")
    export_window.config(bg="#212121")

    text_box = tk.Text(
        export_window,
        bg="#303030",
        fg="white",
        insertbackground="white",
        wrap="none"
    )
    text_box.pack(fill="both", expand=True, padx=5, pady=5)
    text_box.insert("1.0", result)

    tk.Button(
        export_window,
        text="Copy to Clipboard",
        command=lambda: (
            root.clipboard_clear(),
            root.clipboard_append(text_box.get("1.0", "end-1c"))
        ),
        bg="#303030",
        fg="white"
    ).pack(pady=5)

def ExportModsIDs():
    output=[]

    for mod in loaded_mods:
        output.append(mod.modId)

    result = ",".join(output)

    # Open a window containing the generated list
    export_window = tk.Toplevel(root)
    export_window.title("Export Mod List")
    export_window.geometry("700x500")
    export_window.config(bg="#212121")

    text_box = tk.Text(
        export_window,
        bg="#303030",
        fg="white",
        insertbackground="white",
        wrap="none"
    )
    text_box.pack(fill="both", expand=True, padx=5, pady=5)
    text_box.insert("1.0", result)

    tk.Button(
        export_window,
        text="Copy to Clipboard",
        command=lambda: (
            root.clipboard_clear(),
            root.clipboard_append(text_box.get("1.0", "end-1c"))
        ),
        bg="#303030",
        fg="white"
    ).pack(pady=5)

def ExportModsSize():
    total=0

    for mod in loaded_mods:
        total+=mod.size

    result = f"{total} GB"

    # Open a window containing the generated list
    export_window = tk.Toplevel(root)
    export_window.title("Export Mod List")
    export_window.geometry("700x500")
    export_window.config(bg="#212121")

    text_box = tk.Text(
        export_window,
        bg="#303030",
        fg="white",
        insertbackground="white",
        wrap="none"
    )
    text_box.pack(fill="both", expand=True, padx=5, pady=5)
    text_box.insert("1.0", result)

    tk.Button(
        export_window,
        text="Copy to Clipboard",
        command=lambda: (
            root.clipboard_clear(),
            root.clipboard_append(text_box.get("1.0", "end-1c"))
        ),
        bg="#303030",
        fg="white"
    ).pack(pady=5)

tk.Button(
    buttonframe,
    text="Export Mod List",
    command=ExportMods,
    bg="#212121",
    fg="white"
).grid(row=0, column=1, pady=5)

tk.Button(
    buttonframe,
    text="Export Mod Names",
    command=ExportModsName,
    bg="#212121",
    fg="white"
).grid(row=0, column=2, pady=5)

def RemoveMod(entry):
    if entry is None:
        return

    mod_id = entry.modid

    SaveHistory()

    # Remove from manually added IDs
    if mod_id in modlist:
        modlist.remove(mod_id)

    global loaded_mods

    # Remove from displayed mods
    loaded_mods = [
        mod for mod in loaded_mods
        if mod.modId != mod_id
    ]

    # Destroy the entry
    entry.destroy()

    FilterMods()
    UpdateHistoryButtons()

import re

def addtolist():
    new_id = modid.get("1.0", "end-1c").strip()

    if not new_id:
        return

    new_ids = [
        value.strip()
        for value in new_id.split(",")
        if value.strip()
    ]

    # Remove duplicates
    new_ids = list(dict.fromkeys(new_ids))

    # Only add IDs that aren't already present
    new_ids = [
        value for value in new_ids
        if value not in modlist
    ]

    if not new_ids:
        return

    SaveHistory()

    modlist.extend(new_ids)
    modid.delete("1.0", tk.END)

    progress_label.config(text="Loading mods...")
    progress.start(10)
    getmodidbutt.config(state="disabled")

    try:
        Refreshlist()
    finally:
        progress.stop()
        progress_label.config(text="Ready")
        getmodidbutt.config(state="normal")


import_button = tk.Button(
    buttonframe,
    text="Import Mod List",
    command=ImportModList,
    bg="#303030",
    fg="white"
)
import_button.grid(row=1, column=2, pady=0)
size_button = tk.Button(
    buttonframe,
    text="Export Mod Size",
    command=ExportModsSize,
    bg="#303030",
    fg="white"
)
size_button.grid(row=1, column=1, pady=0)
ids_button = tk.Button(
    buttonframe,
    text="Export Mod IDs",
    command=ExportModsSize,
    bg="#303030",
    fg="white"
)
ids_button.grid(row=1, column=0, pady=0)
    
getmodidbutt=tk.Button(buttonframe,text="GetMod",command=addtolist, bg="#212121",fg="White")
getmodidbutt.grid(column=0,row=0)


undo_button = tk.Button(
    buttonframe,
    text="Undo",
    command=Undo,
    bg="#303030",
    fg="white",
    state="disabled"
)
undo_button.grid(row=2, column=0, padx=5, pady=5)

redo_button = tk.Button(
    buttonframe,
    text="Redo",
    command=Redo,
    bg="#303030",
    fg="white",
    state="disabled"
)
redo_button.grid(row=2, column=1, padx=5, pady=5)



class ModEntry(tk.Frame):
    def __init__(
        self, parent, modid, name, size, version,
        remove_callback, row
    ):
        super().__init__(parent, bg="black")

        self.modid = modid
        self.name = name
        self.row = row
        self.selected = tk.BooleanVar(value=False)

        self.grid(
            row=row, column=0, sticky="ew",
            padx=5, pady=2
        )

        self.grid_columnconfigure(1, weight=1)

        tk.Checkbutton(
            self,
            variable=self.selected,
            bg="black",
            activebackground="black",
            selectcolor="#303030"
        ).grid(row=0, column=0, padx=5)

        self.name_label = tk.Label(
            self,
            text=f"{name} ({modid})",
            anchor="w",
            bg="black",
            fg="white",
            width=35
        )
        self.name_label.grid(row=0, column=1, sticky="ew", padx=5)

        tk.Label(
            self, text=f"{size} GB",
            bg="black", fg="white", width=12
        ).grid(row=0, column=2, padx=5)

        tk.Label(
            self, text=version,
            bg="black", fg="white", width=15
        ).grid(row=0, column=3, padx=5)

        tk.Button(
            self,
            text="Remove",
            command=lambda: remove_callback(self),
            bg="#303030",
            fg="white"
        ).grid(row=0, column=4, padx=5)

    def matches(self, query):
        return query.lower() in self.name.lower()

    def update_highlight(self, query):
        if query and query.lower() in self.name.lower():
            self.name_label.config(bg="#665500")
        else:
            self.name_label.config(bg="black")

class Mod():
    def __init__(self):
        self.modId=0
        self.name=""
        self.deps=[]
        self.size=0
        self.ver="Version Not Found | MARSCT"

def getmodlist(ids):
    unique_data = []
    seen = set()

    def fetch_mods(mod_ids):
        for mod_id in mod_ids:
            if mod_id in seen:
                continue

            seen.add(mod_id)

            mod = Getmod(mod_id)

            if mod is None:
                continue

            unique_data.append(mod)

            # Recursively load dependencies
            fetch_mods(mod.deps)

    fetch_mods(ids)
    return unique_data

def Getmod(item):

        def SizeConvert(sizetext: str):
            if not sizetext:
                return 0.0

            text = sizetext.strip().upper()

            try:
                if text.endswith(" KB"):
                    return round(float(text.removesuffix(" KB")) / 1_000_000, 3)
                elif text.endswith(" MB"):
                    return round(float(text.removesuffix(" MB")) / 1_000, 3)
                elif text.endswith(" GB"):
                    return round(float(text.removesuffix(" GB")), 3)
            except ValueError:
                return 0.0

            return 0.0
        import requests
        from bs4 import BeautifulSoup
        import re
        
        itemnew = Mod()
        itemnew.modId=item
        
        try:
            response = requests.get(f"https://reforger.armaplatform.com/workshop/{item}", timeout=15)
            response.raise_for_status()
        except Exception as e:
            print(f"Request failed for {item}: {e}")
            return None
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        version_element = None
        size_element = None
        
        # First attempt – exact selector for Version
        for div in soup.select(".flex.items-center.justify-between.border-b"):
            dt = div.find("dt")
            if dt and dt.text.strip() == "Version":
                version_element = div.find("dd")
                break
        
        # Dependencies from links
        # Find dependency links
        hrefs = [
            a["href"]
            for a in soup.select("a.bg-black\\/75[href]")
        ]

        pattern = re.compile(r"/workshop/([A-Fa-f0-9]+)-")

        dependencies = {
            match.group(1)
            for href in hrefs
            if (match := pattern.search(href))
        }
        
        # Looser selector for version & size
        for row in soup.select('div[class*="flex"][class*="justify-between"][class*="border-b"]'):
            dt = row.find("dt")
            dd = row.find("dd")
            if not dt or not dd:
                continue
            key_text = dt.get_text(strip=True).lower()
            value_text = dd.get_text(strip=True)
            
            if key_text == "version":
                version_element = value_text
            elif "size" in key_text:
                size_element = value_text
        
        itemnew.ver = (
        version_element.get_text(strip=True)
        if hasattr(version_element, "get_text")
        else version_element or "Version not found"
        )
        
        name_element = soup.select_one("h1.text-3xl.font-bold.uppercase")
        itemnew.name = name_element.text.strip() if name_element else "Name not found"

        if "5AE50EC5B8D6F4AE" in dependencies:
                print(name_element,"   ",dependencies)
        
        itemnew.size = SizeConvert(size_element)
        itemnew.deps = dependencies
        
        return itemnew

root.mainloop()