import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database import (
    get_statuses, add_status, add_isolate, filter_isolates_by_date,
    filter_isolates_by_range, get_all_isolates, get_history_for_isolate,
    import_isolate_list
)
from datetime import datetime

def launch_app():
    root = tk.Tk()
    app = IsolateApp(root)
    root.mainloop()

class IsolateApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Isolate Tracker")

        self.name_var = tk.StringVar()
        self.date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        self.status_var = tk.StringVar()
        self.media_var = tk.StringVar()
        self.notes_var = tk.StringVar()

        self.filter_date_var = tk.StringVar()
        self.range_start_var = tk.StringVar()
        self.range_end_var = tk.StringVar()
        self.sort_order_var = tk.StringVar(value="Newest First")

        self.menu = tk.Menu(self.root)
        self.root.config(menu=self.menu)
        self._build_menus()

        self._build_form()
        self._build_filter_section()
        self._build_table()
        self._create_context_menu()

        self.refresh_isolate_names()
        self.load_all_isolates()

    def _build_menus(self):
        edit_menu = tk.Menu(self.menu, tearoff=0)
        edit_menu.add_command(label="Import Isolate List", command=self.import_isolate_list)
        edit_menu.add_command(label="Add New Status", command=self.prompt_add_status)
        self.menu.add_cascade(label="Edit", menu=edit_menu)

        view_menu = tk.Menu(self.menu, tearoff=0)
        view_menu.add_command(label="View Isolate List", command=self.view_catalog)
        self.menu.add_cascade(label="View", menu=view_menu)

    def _build_form(self):
        tk.Label(self.root, text="Isolate Name").grid(row=0, column=0)
        self.name_combo = ttk.Combobox(self.root, textvariable=self.name_var)
        self.name_combo.grid(row=0, column=1)

        tk.Label(self.root, text="Date (YYYY-MM-DD)").grid(row=1, column=0)
        tk.Entry(self.root, textvariable=self.date_var).grid(row=1, column=1)

        tk.Label(self.root, text="Status").grid(row=2, column=0)
        self.status_menu = ttk.Combobox(self.root, textvariable=self.status_var, state='readonly')
        self.status_menu.grid(row=2, column=1)
        self.refresh_statuses()

        tk.Label(self.root, text="Media Type").grid(row=3, column=0)
        tk.Entry(self.root, textvariable=self.media_var).grid(row=3, column=1)

        tk.Label(self.root, text="Notes").grid(row=4, column=0)
        tk.Entry(self.root, textvariable=self.notes_var).grid(row=4, column=1)

        tk.Button(self.root, text="Add Isolate", command=self.save_isolate).grid(row=5, column=0, columnspan=2)

    def _build_filter_section(self):
        tk.Label(self.root, text="Filter by Date").grid(row=6, column=0)
        tk.Entry(self.root, textvariable=self.filter_date_var).grid(row=6, column=1)
        tk.Button(self.root, text="Filter", command=self.filter_by_date).grid(row=6, column=2)

        tk.Label(self.root, text="From").grid(row=7, column=0)
        tk.Entry(self.root, textvariable=self.range_start_var).grid(row=7, column=1)
        tk.Label(self.root, text="To").grid(row=8, column=0)
        tk.Entry(self.root, textvariable=self.range_end_var).grid(row=8, column=1)
        tk.Button(self.root, text="Range Filter", command=self.filter_by_range).grid(row=8, column=2)

        sort_options = ["Newest First", "Oldest First"]
        self.sort_dropdown = ttk.Combobox(self.root, textvariable=self.sort_order_var, values=sort_options, state='readonly')
        self.sort_dropdown.grid(row=9, column=1)
        tk.Button(self.root, text="Show All", command=self.load_all_isolates).grid(row=9, column=2)

    def _build_table(self):
        self.tree = ttk.Treeview(self.root, columns=("Name", "Date", "Status", "Media", "Notes"), show="headings")
        for col in self.tree["columns"]:
            self.tree.heading(col, text=col)
        self.tree.grid(row=10, column=0, columnspan=3)
        self.tree.bind("<Button-3>", self._show_context_menu)

    def _create_context_menu(self):
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="View History for this Isolate", command=self._view_isolate_history)

    def _show_context_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self.context_menu.post(event.x_root, event.y_root)

    def _view_isolate_history(self):
        selected_item = self.tree.selection()
        if not selected_item:
            return

        isolate_name = self.tree.item(selected_item[0])['values'][0]
        history_rows = get_history_for_isolate(isolate_name)

        win = tk.Toplevel(self.root)
        win.title(f"History for {isolate_name}")

        tree = ttk.Treeview(win, columns=("Name", "Date", "Status", "Media", "Notes"), show="headings")
        for col in tree["columns"]:
            tree.heading(col, text=col)
        tree.pack(expand=True, fill='both')

        for row in history_rows:
            tree.insert("", "end", values=row[1:])

    def refresh_statuses(self):
        statuses = get_statuses()
        self.status_lookup = {name: id for id, name in statuses}
        self.status_menu["values"] = list(self.status_lookup.keys())
        if statuses:
            self.status_var.set(statuses[0][0])

    def _is_valid_date(self, date_string):
        try:
            datetime.strptime(date_string, '%Y-%m-%d')
            return True
        except ValueError:
            return False

    def save_isolate(self):
        date_str = self.date_var.get()
        if not date_str or not self._is_valid_date(date_str):
            messagebox.showerror("Invalid Date", "Date is required. Please use YYYY-MM-DD format.")
            return

        data = (
            self.name_var.get(),
            date_str,
            self.status_lookup.get(self.status_var.get()),
            self.media_var.get(),
            self.notes_var.get()
        )
        add_isolate(data)
        self.load_all_isolates()

    def filter_by_date(self):
        date_str = self.filter_date_var.get()
        if not date_str or not self._is_valid_date(date_str):
            messagebox.showerror("Invalid Date", "Date is required for filter. Please use YYYY-MM-DD format.")
            return
        rows = filter_isolates_by_date(date_str)
        self.load_results_to_tree(rows)

    def filter_by_range(self):
        start_str = self.range_start_var.get()
        end_str = self.range_end_var.get()
        if not start_str or not end_str or not self._is_valid_date(start_str) or not self._is_valid_date(end_str):
            messagebox.showerror("Invalid Date", "Both start and end dates are required for range filter. Please use YYYY-MM-DD format.")
            return
        rows = filter_isolates_by_range(start_str, end_str)
        self.load_results_to_tree(rows)

    def load_all_isolates(self):
        order = "DESC" if self.sort_order_var.get() == "Newest First" else "ASC"
        rows = get_all_isolates(order)
        self.load_results_to_tree(rows)

    def load_results_to_tree(self, rows):
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert("", "end", values=row[1:])  # Skip ID

    def prompt_add_status(self):
        win = tk.Toplevel(self.root)
        win.title("Add Status")
        entry = tk.Entry(win)
        entry.pack(padx=10, pady=10)
        tk.Button(win, text="Add", command=lambda: self._add_status(entry.get(), win)).pack(pady=5)

    def _add_status(self, name, win):
        if add_status(name):
            self.refresh_statuses()
            messagebox.showinfo("Success", f"Status '{name}' added.")
        else:
            messagebox.showwarning("Duplicate", f"Status '{name}' already exists.")
        win.destroy()

    def view_catalog(self):
        win = tk.Toplevel(self.root)
        win.title("Isolate List")
        tree = ttk.Treeview(win, columns=("Name", "Media"), show="headings")
        for col in tree["columns"]:
            tree.heading(col, text=col)
        tree.pack(expand=True, fill='both')

        rows = import_isolate_list(view_only=True)
        for row in rows:
            tree.insert("", "end", values=row)

    def refresh_isolate_names(self):
        isolates = import_isolate_list(view_only=True)
        isolate_names = [iso[0] for iso in isolates]
        self.name_combo['values'] = isolate_names

    def import_isolate_list(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if file_path:
            success, message = import_isolate_list(file_path)
            if success:
                self.refresh_isolate_names()
                messagebox.showinfo("Import Complete", f"Imported {message} new isolates.")
            else:
                messagebox.showerror("Import Failed", message)