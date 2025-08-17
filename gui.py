import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
from database import (
    get_statuses, add_status, add_isolate, filter_isolates_by_date,
    filter_isolates_by_range, get_all_isolates, get_history_for_isolate,
    import_isolate_list, delete_isolate_record, update_isolate_record,
    delete_isolate_from_catalog, search_isolates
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

        self.isolate_media_map = {}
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

        self._build_search_section()
        self._build_form()
        self._build_filter_section()
        self._build_table()
        self._create_context_menu()

        self.refresh_isolate_names()
        self.load_all_isolates()

        self._build_edit_delete_buttons()

    def _build_menus(self):
        file_menu = tk.Menu(self.menu, tearoff=0)
        file_menu.add_command(label="Export to CSV...", command=self.export_to_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        self.menu.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(self.menu, tearoff=0)
        edit_menu.add_command(label="Import Isolate List", command=self.import_isolate_list)
        edit_menu.add_command(label="Add New Status", command=self.prompt_add_status)
        self.menu.add_cascade(label="Edit", menu=edit_menu)

        view_menu = tk.Menu(self.menu, tearoff=0)
        view_menu.add_command(label="View Isolate List", command=self.view_catalog)
        self.menu.add_cascade(label="View", menu=view_menu)

    def _build_search_section(self):
        search_frame = tk.Frame(self.root, padx=5, pady=5)
        search_frame.grid(row=0, column=0, columnspan=3, sticky='ew')

        tk.Label(search_frame, text="Search:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, expand=True, fill='x', padx=5)

        tk.Button(search_frame, text="Search", command=self.search_records).pack(side=tk.LEFT)
        tk.Button(search_frame, text="Clear", command=self.clear_search).pack(side=tk.LEFT, padx=5)

    def _build_form(self):
        form_frame = tk.LabelFrame(self.root, text="Log New Streak", padx=5, pady=5)
        form_frame.grid(row=1, column=0, columnspan=3, sticky='ew', padx=5)

        tk.Label(form_frame, text="Isolate Name").grid(row=0, column=0)
        self.name_combo = ttk.Combobox(form_frame, textvariable=self.name_var)
        self.name_combo.grid(row=0, column=1)
        self.name_combo.bind('<<ComboboxSelected>>', self.on_isolate_selected)

        tk.Label(form_frame, text="Date (YYYY-MM-DD)").grid(row=1, column=0)
        tk.Entry(form_frame, textvariable=self.date_var).grid(row=1, column=1)

        tk.Label(form_frame, text="Status").grid(row=2, column=0)
        self.status_menu = ttk.Combobox(form_frame, textvariable=self.status_var, state='readonly')
        self.status_menu.grid(row=2, column=1)
        self.refresh_statuses()

        tk.Label(form_frame, text="Media Type").grid(row=3, column=0)
        tk.Entry(form_frame, textvariable=self.media_var).grid(row=3, column=1)

        tk.Label(form_frame, text="Notes").grid(row=4, column=0)
        tk.Entry(form_frame, textvariable=self.notes_var).grid(row=4, column=1)

        tk.Button(form_frame, text="Log New Streak", command=self.save_isolate).grid(row=5, column=0, columnspan=2, pady=5)

    def _build_filter_section(self):
        filter_frame = tk.LabelFrame(self.root, text="Filters and Sorting", padx=5, pady=5)
        filter_frame.grid(row=2, column=0, columnspan=3, sticky='ew', padx=5)

        tk.Label(filter_frame, text="Filter by Date").grid(row=0, column=0)
        tk.Entry(filter_frame, textvariable=self.filter_date_var).grid(row=0, column=1)
        tk.Button(filter_frame, text="Filter", command=self.filter_by_date).grid(row=0, column=2)

        tk.Label(filter_frame, text="From").grid(row=1, column=0)
        tk.Entry(filter_frame, textvariable=self.range_start_var).grid(row=1, column=1)
        tk.Label(filter_frame, text="To").grid(row=2, column=0)
        tk.Entry(filter_frame, textvariable=self.range_end_var).grid(row=2, column=1)
        tk.Button(filter_frame, text="Range Filter", command=self.filter_by_range).grid(row=2, column=2, rowspan=2, sticky='s')

        sort_options = ["Newest First", "Oldest First"]
        self.sort_dropdown = ttk.Combobox(filter_frame, textvariable=self.sort_order_var, values=sort_options, state='readonly')
        self.sort_dropdown.grid(row=3, column=1)
        tk.Button(filter_frame, text="Show All / Clear", command=self.load_all_isolates).grid(row=3, column=2)

    def _build_table(self):
        table_frame = tk.Frame(self.root)
        table_frame.grid(row=3, column=0, columnspan=3, sticky='nsew', padx=5, pady=5)
        self.root.grid_rowconfigure(3, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(table_frame, columns=("ID", "Name", "Date", "Status", "Media", "Notes"), show="headings")
        self.tree.column("ID", width=0, stretch=tk.NO)
        for col in self.tree["columns"]:
            if col == "ID": continue
            self.tree.heading(col, text=col)
        self.tree.pack(side=tk.LEFT, expand=True, fill='both')

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scrollbar.set)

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
        self.status_id_lookup = {id: name for id, name in statuses}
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
            record_id, name, date, status_id, media, notes = row
            status_name = self.status_id_lookup.get(status_id, "Unknown")
            self.tree.insert("", "end", values=(record_id, name, date, status_name, media, notes))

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

        tree_frame = tk.Frame(win)
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)

        tree = ttk.Treeview(tree_frame, columns=("Name", "Media"), show="headings")
        for col in tree["columns"]:
            tree.heading(col, text=col)
        tree.pack(side='left', expand=True, fill='both')

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        scrollbar.pack(side='right', fill='y')
        tree.configure(yscrollcommand=scrollbar.set)

        def populate_catalog_tree():
            for i in tree.get_children():
                tree.delete(i)
            rows = import_isolate_list(view_only=True)
            for row in rows:
                tree.insert("", "end", values=row)

        def delete_selected_isolate():
            selected_item = tree.selection()
            if not selected_item:
                messagebox.showwarning("No Selection", "Please select an isolate to delete.", parent=win)
                return

            isolate_name = tree.item(selected_item[0])['values'][0]

            if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{isolate_name}'? This will also delete ALL associated streak records.", parent=win):
                delete_isolate_from_catalog(isolate_name)
                populate_catalog_tree()
                self.refresh_isolate_names()
                self.load_all_isolates()
                messagebox.showinfo("Success", f"Isolate '{isolate_name}' deleted.", parent=win)

        populate_catalog_tree()

        delete_button = tk.Button(win, text="Delete Selected Isolate", command=delete_selected_isolate)
        delete_button.pack(pady=5)

    def on_isolate_selected(self, event):
        """Called when an isolate is selected from the combobox."""
        selected_isolate = self.name_var.get()
        media_type = self.isolate_media_map.get(selected_isolate, "")
        self.media_var.set(media_type)

    def refresh_isolate_names(self):
        isolates_data = import_isolate_list(view_only=True)
        self.isolate_media_map = {name: media_type for name, media_type in isolates_data}
        isolate_names = list(self.isolate_media_map.keys())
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

    def export_to_csv(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            with open(file_path, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)

                headers = [col for col in self.tree['columns'] if col != 'ID']
                writer.writerow(headers)

                for child in self.tree.get_children():
                    row_values = self.tree.item(child)['values'][1:]
                    writer.writerow(row_values)

            messagebox.showinfo("Export Successful", f"Data exported to {file_path}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"An error occurred: {e}")

    def search_records(self):
        search_term = self.search_var.get()
        if not search_term:
            self.load_all_isolates()
            return
        rows = search_isolates(search_term)
        self.load_results_to_tree(rows)

    def clear_search(self):
        self.search_var.set("")
        self.load_all_isolates()

    def _build_edit_delete_buttons(self):
        button_frame = tk.Frame(self.root)
        button_frame.grid(row=11, column=0, columnspan=3, sticky='ew')
        tk.Button(button_frame, text="Edit Selected Record", command=self.edit_record).pack(side=tk.LEFT, padx=5, pady=5)
        tk.Button(button_frame, text="Delete Selected Record", command=self.delete_record).pack(side=tk.LEFT, padx=5, pady=5)

    def edit_record(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a record to edit.")
            return

        values = self.tree.item(selected_item[0])['values']
        record_id, name, date, status_name, media, notes = values

        win = tk.Toplevel(self.root)
        win.title("Edit Record")

        name_var = tk.StringVar(value=name)
        date_var = tk.StringVar(value=date)
        status_var = tk.StringVar(value=status_name)
        media_var = tk.StringVar(value=media)
        notes_var = tk.StringVar(value=notes)

        form_frame = tk.Frame(win, padx=10, pady=10)
        form_frame.pack(expand=True, fill='both')

        tk.Label(form_frame, text="Isolate Name").grid(row=0, column=0, sticky='w')
        name_combo = ttk.Combobox(form_frame, textvariable=name_var, values=self.name_combo['values'])
        name_combo.grid(row=0, column=1, sticky='ew')

        tk.Label(form_frame, text="Date (YYYY-MM-DD)").grid(row=1, column=0, sticky='w')
        tk.Entry(form_frame, textvariable=date_var).grid(row=1, column=1, sticky='ew')

        tk.Label(form_frame, text="Status").grid(row=2, column=0, sticky='w')
        status_menu = ttk.Combobox(form_frame, textvariable=status_var, values=self.status_menu['values'], state='readonly')
        status_menu.grid(row=2, column=1, sticky='ew')

        tk.Label(form_frame, text="Media Type").grid(row=3, column=0, sticky='w')
        tk.Entry(form_frame, textvariable=media_var).grid(row=3, column=1, sticky='ew')

        tk.Label(form_frame, text="Notes").grid(row=4, column=0, sticky='w')
        tk.Entry(form_frame, textvariable=notes_var).grid(row=4, column=1, sticky='ew')

        save_button = tk.Button(win, text="Save Changes", command=lambda: self.save_edit(
            win, record_id, name_var.get(), date_var.get(), status_var.get(), media_var.get(), notes_var.get()
        ))
        save_button.pack(pady=10)

    def save_edit(self, win, record_id, name, date, status_name, media, notes):
        if not self._is_valid_date(date):
            messagebox.showerror("Invalid Date", "Please use YYYY-MM-DD format.", parent=win)
            return

        status_id = self.status_lookup.get(status_name)
        if status_id is None:
            messagebox.showerror("Invalid Status", "Please select a valid status.", parent=win)
            return

        data = (name, date, status_id, media, notes)
        update_isolate_record(record_id, data)

        win.destroy()
        self.load_all_isolates()
        messagebox.showinfo("Success", "Record updated successfully.")

    def delete_record(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a record to delete.")
            return

        record_id = self.tree.item(selected_item[0])['values'][0]

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete this record?"):
            delete_isolate_record(record_id)
            self.load_all_isolates()
            messagebox.showinfo("Success", "Record deleted successfully.")