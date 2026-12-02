import json
import os
import pathlib
import shutil
import threading
import time
import webbrowser

import customtkinter as ctk
from tkinter import ttk, filedialog
import tkinter as tk
from tkinter import messagebox

TRANSLATIONS_PATH = pathlib.Path(__file__).with_name("translations.json")


with TRANSLATIONS_PATH.open(encoding="utf-8") as file:
    translations = json.load(file)

current_language = "en"
isModified = False
REPOSITORY_URL = "https://github.com/Delerand/CleanerApp"


def tr(key):
    return translations[current_language][key]


def removeRows(indices):
    global isModified

    rowIds = treeview.get_children()
    indices = sorted(set(indices), reverse=True)
    for index in indices:
        if 0 <= index < len(folders):
            if index < len(rowIds):
                treeview.delete(rowIds[index])
            del isChecked[index]
            del folders[index]
            del sizes[index]

    if indices:
        isModified = True


def closeWindow():
    if isModified:
        if not messagebox.askyesno(
            tr("warning_title"),
            tr("unsaved_close_warning")
        ):
            return
    window.destroy()


def finishCleaning(isFine, missingFolders):
    missingKeys = {
        os.path.normcase(os.path.realpath(path))
        for path in missingFolders
    }
    missingIndices = [
        index for index, folder in enumerate(folders)
        if os.path.normcase(os.path.realpath(folder)) in missingKeys
        or not os.path.isdir(folder)
    ]
    missingFolders = [folders[index] for index in missingIndices]

    if missingIndices:
        removeRows(missingIndices)

    resetAfterFinishing()

    if any(
        isChecked[index] and sizes[index] != tr("size_zero")
        for index in range(len(folders))
    ):
        isFine = False

    if missingFolders:
        messagebox.showwarning(
            tr("warning_title"),
            tr("missing_folders_removed").format(
                folders="\n".join(missingFolders)
            )
        )

    if isFine and not missingFolders:
        messagebox.showinfo(tr("success_title"), tr("clean_success"))
    elif not isFine:
        messagebox.showwarning(tr("warning_title"), tr("clean_partial_failure"))

def clearSelected():
    missingIndices = [index for index, folder in enumerate(folders) if not os.path.isdir(folder)]
    missingFolders = [folders[index] for index in missingIndices]
    if missingIndices:
        removeRows(missingIndices)
        messagebox.showwarning(
            tr("warning_title"),
            tr("missing_folders_removed").format(folders="\n".join(missingFolders))
        )

    if not isChecked.count(True):
        if not missingFolders:
            messagebox.showwarning(tr("warning_title"), tr("no_folder_selected"))
        return

    print("")
    for i in range(len(isChecked)):
        print(isChecked[i], "-", folders[i], "-", sizes[i])

    if messagebox.askyesno(tr("warning_title"), tr("confirm_clear")):
        progressBarStart()
        treeview.unbind("<Button-1>")
        clearCacheButton.configure(state="disabled")
        addFolderButton.configure(state="disabled")
        removeFolderButton.configure(state="disabled")

        cleaningThread = threading.Thread(target=cleaning)
        cleaningThread.start()

def cleaning():
    isFine = True
    missingFolders = []
    selectedFolders = [folder for checked, folder in zip(isChecked, folders) if checked]

    try:
        for folder in selectedFolders:
            try:
                filenames = os.listdir(folder)
            except FileNotFoundError:
                missingFolders.append(folder)
                continue
            except OSError as e:
                isFine = False
                print(tr("delete_failed").format(file_path=folder, error=e))
                continue

            for filename in filenames:
                file_path = os.path.join(folder, filename)
                try:
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path, ignore_errors=True)
                except FileNotFoundError as e:
                    if not os.path.isdir(folder):
                        missingFolders.append(folder)
                        break
                except OSError as e:
                    isFine = False
                    print(tr("delete_failed").format(file_path=file_path, error=e))

            if not os.path.isdir(folder) and folder not in missingFolders:
                missingFolders.append(folder)

    except Exception as e:
        isFine = False
        print(tr("delete_failed").format(file_path=folder, error=e))
    finally:
        try:
            window.after(0, finishCleaning, isFine, missingFolders)
        except tk.TclError:
            pass

def OSAwareness():
    global tempFolder, chromeCacheFolder, system, hasChrome
    system = os.name

    if system == 'nt':  # Windows
        chromeCacheFolder = os.path.join(os.environ['LOCALAPPDATA'], 'Google', 'Chrome', 'User Data', 'Default',
                                         'Cache')
        tempFolder = r"C:/Windows/Temp"
    elif system == 'posix':  # macOS или Linux
        chromeCacheFolder = os.path.join(os.path.expanduser('~'), '.cache', 'google-chrome', 'Default', 'Cache')
        tempFolder = os.path.join(os.path.expanduser('~'), '.cache')
    else:
        messagebox.showerror(tr("critical_error_title"), tr("unsupported_os"))

    if os.path.exists(chromeCacheFolder):
        hasChrome = True


def getSize(path):
    def raiseWalkError(error):
        raise error

    try:
        if not os.path.isdir(path):
            raise FileNotFoundError(tr("folder_not_found").format(path=path))

        totalSize = 0
        for dirpath, _, filenames in os.walk(path, onerror=raiseWalkError):
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                if not os.path.islink(file_path):
                    totalSize += os.path.getsize(file_path)

    except OSError as e:
        print(e)
        messagebox.showerror(
            tr("error_title"),
            tr("read_folder_failed").format(path=path, error=e)
        )
        return "N/A"

    if totalSize == 0:
        return tr("size_zero")
    elif totalSize < 1048576:
        return tr("size_under_mb")
    else:
        megabytes = (totalSize + 1048575) // 1048576
        return tr("size_mb").format(megabytes=megabytes)


def constructEntry(path, size):
    if size == "N/A":
        return None

    folders.append(path)
    isChecked.append(True)
    sizes.append(size)
    return treeview.insert(
        "",
        tk.END,
        text="✔️",
        values=(path, size)
    )


def updateRow(event):
    global isModified
    row = treeview.identify_row(event.y)
    print(row)

    if not row:
        return

    rows = treeview.get_children()
    if row not in rows:
        return

    rowIndex = rows.index(row)
    if rowIndex >= len(isChecked) or rowIndex >= len(folders):
        return

    if isChecked[rowIndex]:
        treeview.item(row, text=" ")
        isChecked[rowIndex] = False
    else:
        treeview.item(row, text="✔️")
        isChecked[rowIndex] = True
    isModified = True

    if (
        system == "posix"
        and hasChrome
        and isChecked[rowIndex]
        and os.path.normcase(os.path.realpath(folders[rowIndex]))
        == os.path.normcase(os.path.realpath(tempFolder))
    ):
        chromePath = os.path.normcase(os.path.realpath(chromeCacheFolder))
        for chromeIndex, folder in enumerate(folders):
            if os.path.normcase(os.path.realpath(folder)) == chromePath:
                if chromeIndex < len(isChecked) and chromeIndex < len(rows):
                    isChecked[chromeIndex] = True
                    treeview.item(rows[chromeIndex], text="✔️")
                break

def createTable():
    global treeview

    treeview = ttk.Treeview(listFrame, columns=("folder", "size"))

    treeview.column("#0", width=7 * vw)
    treeview.column("folder", width=80 * vw)
    treeview.column("size", width=10 * vw)

    treeview.heading("#0", text="✅")
    treeview.heading("folder", text=tr("table_folder"))
    treeview.heading("size", text=tr("table_size"))

    treeview.grid(padx=10)

    treeview.bind("<Button 1>", updateRow)
    treeview.bind("<Triple-Button 1>", deleteRow)


def loadDefaultTable():
    treeview.set(constructEntry(tempFolder, getSize(tempFolder)))

    if hasChrome:
        treeview.set(constructEntry(chromeCacheFolder.replace("\\", "/"), getSize(chromeCacheFolder)))


def constructTable():
    for i in range(len(isChecked)):
        t = " "
        if isChecked[i]: t = "✔️"

        treeview.insert(
            "",
            tk.END,
            text=t,
            values=(folders[i], sizes[i])
        )


def deleteRow(event):
    global isModified
    row = treeview.identify_row(event.y)

    if not row:
        return

    rows = list(treeview.get_children())
    if row in rows:
        removeRows([rows.index(row)])


def removeSelectedRows():
    selectedRows = list(treeview.selection())
    if not selectedRows:
        messagebox.showwarning(tr("warning_title"), tr("no_row_selected"))
        return

    rows = list(treeview.get_children())
    indices = [rows.index(row) for row in selectedRows if row in rows]
    removeRows(indices)

def openDir():
    global folders, treeview, isModified
    currentElement = filedialog.askdirectory()

    if currentElement:
        i = 1
        for prevElement in folders:
            if prevElement == currentElement:
                messagebox.showerror(tr("error_title"), tr("folder_already_added"))
                return
            if prevElement + "/" in currentElement:
                if messagebox.askyesno(tr("error_title"), tr("parent_folder_exists")):
                    row = "I" + "{:03X}".format(i)
                    treeview.item(row, values=(currentElement, getSize(currentElement)))
                    folders[i - 1] = currentElement
                    isModified = True
                return
            if currentElement + "/" in prevElement:
                if messagebox.askyesno(tr("warning_title"), tr("child_folder_exists")):
                    row = "I" + "{:03X}".format(i)
                    treeview.item(row,
                                  values=(currentElement, getSize(currentElement)))
                    folders[i - 1] = currentElement
                    isModified = True
                return
            i += 1

        if constructEntry(currentElement, getSize(currentElement)) is not None:
            isModified = True
    print(isChecked)


def progressBarStart():
    global statusBar
    statusBar.pack_forget()

    statusBar = ctk.CTkProgressBar(window, orientation=tk.HORIZONTAL, progress_color="#66A670", width=80 * vw,
                                   height=5 * vh, mode="indeterminate", indeterminate_speed=2)
    statusBar.start()

    statusBar.pack(pady=5 * vh)


def resetAfterFinishing():
    global statusBar
    statusBar.pack_forget()

    statusBar = ctk.CTkLabel(window, text="😊", font=("Arial", 14 * vh))
    statusBar.pack()

    for index, row in enumerate(treeview.get_children()):
        sizes[index] = getSize(folders[index])
        treeview.set(row, column="size", value=sizes[index])

    treeview.bind("<Button 1>", updateRow)
    treeview.bind("<Triple-Button 1>", deleteRow)
    clearCacheButton.configure(state="normal")
    addFolderButton.configure(state="normal")
    removeFolderButton.configure(state="normal")

def checkForConfig():
    global configPath
    if os.path.exists("params.clnr"):
        with open("params.clnr", "r") as params:
            path = params.read()
            if os.path.exists(path):
                return path
            else:
                return os.getcwd()
    else:
        return os.getcwd()


def saveConfig():
    global isModified
    savePath = filedialog.asksaveasfile(
        initialfile="cleanerConfig",
        initialdir=configPath,
        defaultextension=".json",
        filetypes=[(tr("filetype_json"), "*.json"), (tr("filetype_all"), "*.*")]
    )
    if not savePath:
        return

    saveFileName = savePath.name
    savePath.close()
    listOfTuples = list(zip(isChecked, folders, sizes))

    with open(saveFileName, "w", encoding="utf-8") as out:
        json.dump(listOfTuples, out, indent=4)

    with open("params.clnr", "w", encoding="utf-8") as paramsFile:
        paramsFile.write(str(saveFileName))

    isModified = False

def loadConfig():
    if pathlib.Path.is_file(pathlib.Path(configPath)):
        try:
            errors = ""
            with open(configPath, "r") as file:
                data = json.load(file)
                print(data)

                for i in data:
                    if len(i) == 3 and type(i[0]) is bool:
                        if os.path.exists(i[1]):
                            isChecked.append(i[0])
                            folders.append(i[1])
                            sizes.append(i[2])
                        else:
                            errors += tr("folder_does_not_exist").format(path=i[1]) + "\n"
                    else:
                        errors += tr("invalid_config_entry")

            if errors:
                messagebox.showwarning(tr("warning_title"), tr("load_errors").format(errors=errors))
            constructTable()

        except Exception:
            loadDefaultTable()
    else:
        loadDefaultTable()


window = ctk.CTk()
ctk.set_appearance_mode("dark")
isChecked = []
folders = []
sizes = []
tempFolder, chromeCacheFolder = "", ""
system = ""
configPath = checkForConfig()

hasChrome = False
OSAwareness()

# Получает разрешение экрана
screenWidth = window.winfo_screenwidth()
screenHeight = window.winfo_screenheight()

hScale, wScale = 3, 4

# vw = screenWidth // wScale // 100
# vh = screenHeight // hScale // 100

vw = 6
vh = 4

print(vh, vw)
print(screenWidth, screenHeight)

window.title(tr("window_title"))

# Задает размер окна относительно разрешения экрана
# window.geometry(f"{screenWidth // wScale}x{screenHeight // hScale}")
window.geometry(f"640x540")
window.resizable(0, 0)


def do_nothing():
    print("Menu item clicked")



def refreshList():
    for index, row in enumerate(treeview.get_children()):
        sizes[index] = getSize(folders[index])
        treeview.set(row, column="size", value=sizes[index])


def importConfig():
    global isChecked, folders, sizes, isModified

    importPath = filedialog.askopenfilename(
        title=tr("menu_import"),
        filetypes=[(tr("filetype_json"), "*.json"), (tr("filetype_all"), "*.*")]
    )

    if not importPath:
        return

    try:
        with open(importPath, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            raise ValueError(tr("invalid_config_file"))
    except (OSError, json.JSONDecodeError, ValueError) as e:
        messagebox.showerror(
            tr("error_title"),
            tr("import_file_error").format(error=e)
        )
        return

    importedChecked = []
    importedFolders = []
    errors = ""

    for item in data:
        if not isinstance(item, list) or len(item) != 3 or type(item[0]) is not bool:
            errors += tr("invalid_config_entry")
            continue

        if not isinstance(item[1], str):
            errors += tr("invalid_config_entry")
            continue

        if not os.path.isdir(item[1]):
            errors += tr("folder_does_not_exist").format(path=item[1]) + "\n"
            continue

        importedChecked.append(item[0])
        importedFolders.append(item[1])

    if not importedFolders:
        messagebox.showwarning(tr("warning_title"), tr("no_valid_folders"))
        return

    isChecked[:] = importedChecked
    folders[:] = importedFolders
    sizes[:] = [getSize(path) for path in folders]
    isModified = True

    for row in treeview.get_children():
        treeview.delete(row)
    constructTable()

    if errors:
        messagebox.showwarning(
            tr("warning_title"),
            tr("load_errors").format(errors=errors)
        )


def openGuide():
    webbrowser.open(REPOSITORY_URL)


def changeLanguage(language):
    global current_language

    if language not in translations:
        return

    current_language = language
    window.title(tr("window_title"))
    treeview.heading("folder", text=tr("table_folder"))
    treeview.heading("size", text=tr("table_size"))
    label.configure(text=tr("folder_list_title"))
    addFolderButton.configure(text=tr("add_folder_button"))
    removeFolderButton.configure(text=tr("remove_folder_button"))
    clearCacheButton.configure(text=tr("clear_button"))

    file_menu.entryconfigure(0, label=tr("menu_save"))
    file_menu.entryconfigure(1, label=tr("menu_import"))
    file_menu.entryconfigure(3, label=tr("menu_refresh"))
    file_menu.entryconfigure(5, label=tr("menu_guide"))
    file_menu.entryconfigure(6, label=tr("menu_exit"))
    file_menu.entryconfigure(8, label=tr("menu_language"))
    menu_bar.entryconfigure(0, label=tr("menu"))
    language_menu.entryconfigure(0, label=tr("language_ru"))
    language_menu.entryconfigure(1, label=tr("language_en"))

    refreshList()


menu_bar = tk.Menu(window, tearoff=0)

file_menu = tk.Menu(menu_bar, tearoff=0)
file_menu.add_command(label=tr("menu_save"), command=saveConfig)
file_menu.add_command(label=tr("menu_import"), command=importConfig)
file_menu.add_separator()
file_menu.add_command(label=tr("menu_refresh"), command=refreshList)
file_menu.add_separator()
file_menu.add_command(label=tr("menu_guide"), command=openGuide)
file_menu.add_command(label=tr("menu_exit"), command=closeWindow)
file_menu.add_separator()

language_var = tk.StringVar(value=current_language)
language_menu = tk.Menu(file_menu, tearoff=0)
language_menu.add_radiobutton(
    label=tr("language_ru"),
    variable=language_var,
    value="ru",
    command=lambda: changeLanguage(language_var.get())
)
language_menu.add_radiobutton(
    label=tr("language_en"),
    variable=language_var,
    value="en",
    command=lambda: changeLanguage(language_var.get())
)
file_menu.add_cascade(label=tr("menu_language"), menu=language_menu)
menu_bar.add_cascade(label=tr("menu"), menu=file_menu)

window.config(menu=menu_bar)
window.protocol("WM_DELETE_WINDOW", closeWindow)

listFrame = ctk.CTkScrollableFrame(window, width=100 * vw, height=60 * vh)
listFrame.pack(pady=5 * vh)

label = ctk.CTkLabel(listFrame, text=tr("folder_list_title"))
label.grid(pady=10)

style = ttk.Style()
style.theme_use("default")
style.configure("Treeview",
                background="#2a2d2e",
                foreground="white",
                rowheight=25,
                fieldbackground="#343638",
                bordercolor="#343638",
                borderwidth=0)
style.map('Treeview', background=[('selected', '#3C5368')])
style.configure("Treeview.Heading",
                background="#565b5e",
                foreground="white",
                relief="flat")
style.map("Treeview.Heading",
          background=[('active', '#3484F0')])

createTable()

loadConfig()

addFolderButton = ctk.CTkButton(window, width=50 * vw, height=10 * vh, command=openDir, text=tr("add_folder_button"),
                                font=("TkDefaultFont", 5 * vh))

addFolderButton.pack(pady=10)

removeFolderButton = ctk.CTkButton(window, width=50 * vw, height=10 * vh, command=removeSelectedRows, text=tr("remove_folder_button"),
                                  font=("TkDefaultFont", 5 * vh))
removeFolderButton.pack()

clearCacheButton = ctk.CTkButton(window, width=50 * vw, height=10 * vh, command=clearSelected, text=tr("clear_button"),
                                 font=("TkDefaultFont", 5 * vh))
clearCacheButton.pack(pady=10)

statusBar = ctk.CTkLabel(window, text="😊", font=("Arial", 14 * vh))
statusBar.pack()

window.mainloop()
