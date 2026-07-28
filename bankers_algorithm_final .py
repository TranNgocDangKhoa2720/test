import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
import copy

def compute_need(max_matrix, alloc_matrix):
    n = len(max_matrix)
    m = len(max_matrix[0])
    return [[max_matrix[i][j] - alloc_matrix[i][j] for j in range(m)] for i in range(n)]

def run_safety_check(available, allocation, need, log_cb=None):
    def log(msg):
        if log_cb:
            log_cb(msg)
    n = len(allocation)
    m = len(available)
    work   = list(available)
    finish = [False] * n
    sequence = []
    log(f"  Initialize: Work = {work}")
    log(f"  Finish   = {finish}\n")
    for _ in range(n):
        found = False
        for i in range(n):
            if finish[i]:
                continue
            if all(need[i][j] <= work[j] for j in range(m)):
                log(f"  ✔ P{i} satisfies Need{need[i]} ≤ Work{work}")
                work = [work[j] + allocation[i][j] for j in range(m)]
                finish[i] = True
                sequence.append(i)
                log(f"    → Work new = {work}, Finish[P{i}] = True\n")
                found = True
                break
        if not found:
            break
    is_safe = all(finish)
    if is_safe:
        log(f"All Finish = True → System is SAFE.")
        log(f"  Safe sequence: {' → '.join('P'+str(p) for p in sequence)}")
    else:
        blocked = [f"P{i}" for i in range(n) if not finish[i]]
        log(f"  Finish = {finish}")
        log(f"  Blocked processes: {blocked} → DEADLOCK POSSIBILITY")
    return is_safe, sequence

def handle_request(proc_idx, request, available, allocation, need, log_cb=None):
    def log(msg):
        if log_cb:
            log_cb(msg)
    m = len(available)
    log(f"Process P{proc_idx} requests resources: {request}")
    if any(request[j] > need[proc_idx][j] for j in range(m)):
        msg = (f"  Error: Request{request} > Need{need[proc_idx]}\n"
               f"     → Process requested more than its maximum claim!\n"
               f"     → REJECT REQUEST.")
        log(msg)
        return False, available, allocation, need, []
    if any(request[j] > available[j] for j in range(m)):
        msg = (f"  Request{request} > Available{available}\n"
               f"     → Not enough available resources, P{proc_idx} must wait.\n"
               f"     → REJECT REQUEST.")
        log(msg)
        return False, available, allocation, need, []
    log(f"  ✔ Request ≤ Need and Request ≤ Available → Proceeding with simulation...")
    new_available  = [available[j]  - request[j]             for j in range(m)]
    new_allocation = copy.deepcopy(allocation)
    new_allocation[proc_idx] = [allocation[proc_idx][j] + request[j] for j in range(m)]
    new_need       = copy.deepcopy(need)
    new_need[proc_idx]       = [need[proc_idx][j]       - request[j] for j in range(m)]
    log(f"  Simulating allocation: Available  = {new_available}")
    log(f"           Allocation[P{proc_idx}] = {new_allocation[proc_idx]}")
    log(f"           Need[P{proc_idx}]       = {new_need[proc_idx]}\n")
    log("  Running Safety Algorithm with the new state...\n")
    is_safe, sequence = run_safety_check(new_available, new_allocation, new_need, log_cb)
    if is_safe:
        log(f"\n  Allocation ACCEPTED. Updating system state.")
        return True, new_available, new_allocation, new_need, sequence
    else:
        log(f"\n  ROLLBACK: State restored to before allocation.")
        log(f"  Request from P{proc_idx} REJECTED (deadlock risk).")
        return False, available, allocation, need, []
CLR = {
    "bg"        : "#0d1117",
    "panel"     : "#161b22",
    "border"    : "#30363d",
    "accent"    : "#58a6ff",
    "accent2"   : "#3fb950",
    "warn"      : "#f85149",
    "yellow"    : "#e3b341",
    "text"      : "#e6edf3",
    "text_dim"  : "#8b949e",
    "entry_bg"  : "#21262d",
    "entry_fg"  : "#79c0ff",
    "header_bg" : "#1c2128",
    "safe"      : "#238636",
    "unsafe"    : "#da3633",
    "log_bg"    : "#010409",
    "log_fg"    : "#7ee787",
}

FONT_MONO  = ("Consolas", 10)
FONT_LABEL = ("Segoe UI", 10)
FONT_TITLE = ("Segoe UI Semibold", 11)
FONT_H1    = ("Segoe UI Semibold", 16)

class BankerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Banker's Algorithm Simulator")
        self.configure(bg=CLR["bg"])
        self.resizable(True, True)
        self.minsize(920, 700)
        self.n = 0
        self.m = 0
        self.available  = []
        self.allocation = []
        self.max_matrix = []
        self.need       = []
        self.n_var = tk.StringVar(value="5")
        self.m_var = tk.StringVar(value="3")
        self.avail_entries  = []
        self.max_entries    = []
        self.alloc_entries  = []
        self.need_labels    = []
        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self, bg=CLR["panel"], height=56)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text=" BANKER'S ALGORITHM SIMULATOR",
            bg=CLR["panel"], fg=CLR["accent"],
            font=("Segoe UI Semibold", 14),
        ).pack(side="left", padx=16, pady=12)
        tk.Label(
            header,
            text="Deadlock Avoidance — Operating Systems",
            bg=CLR["panel"], fg=CLR["text_dim"],
            font=("Segoe UI", 10),
        ).pack(side="right", padx=16)
        body = tk.Frame(self, bg=CLR["bg"])
        body.pack(fill="both", expand=True, padx=12, pady=8)
        left = tk.Frame(body, bg=CLR["bg"])
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(body, bg=CLR["bg"], width=320)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)
        self._build_config_panel(left)
        self._build_tables(left)
        self._build_controls(right)
        self._build_log(right)

    def _build_config_panel(self, parent):
        frame = tk.LabelFrame(
            parent, text="  SYSTEM CONFIGURATION  ",
            bg=CLR["panel"], fg=CLR["accent"],
            font=FONT_TITLE, bd=1, relief="flat",
            highlightbackground=CLR["border"],
            highlightthickness=1,
        )
        frame.pack(fill="x", pady=(0, 8))
        inner = tk.Frame(frame, bg=CLR["panel"])
        inner.pack(padx=12, pady=8)
        tk.Label(inner, text="Number of processes (n):",
                 bg=CLR["panel"], fg=CLR["text"], font=FONT_LABEL).grid(
            row=0, column=0, sticky="e", padx=6, pady=4)
        tk.Entry(inner, textvariable=self.n_var, width=6,
                 bg=CLR["entry_bg"], fg=CLR["entry_fg"],
                 insertbackground=CLR["accent"], relief="flat",
                 font=FONT_MONO, justify="center").grid(row=0, column=1, padx=4)
        tk.Label(inner, text="Number of resource types (m):",
                 bg=CLR["panel"], fg=CLR["text"], font=FONT_LABEL).grid(
            row=0, column=2, sticky="e", padx=(16, 6), pady=4)
        tk.Entry(inner, textvariable=self.m_var, width=6,
                 bg=CLR["entry_bg"], fg=CLR["entry_fg"],
                 insertbackground=CLR["accent"], relief="flat",
                 font=FONT_MONO, justify="center").grid(row=0, column=3, padx=4)
        tk.Button(
            inner, text="Create Input Tables",
            command=self._create_table,
            bg=CLR["accent"], fg=CLR["bg"],
            font=("Segoe UI Semibold", 10),
            relief="flat", cursor="hand2",
            padx=14, pady=5,
        ).grid(row=0, column=4, padx=(20, 0))

       
    def _build_tables(self, parent):
        self.table_frame = tk.Frame(parent, bg=CLR["bg"])
        self.table_frame.pack(fill="both", expand=True)
        self.placeholder = tk.Label(
            self.table_frame,
            text='Enter n and m then click "Create Input Tables"',
            bg=CLR["bg"], fg=CLR["text_dim"],
            font=("Segoe UI", 12),
        )
        self.placeholder.pack(expand=True)

    def _build_controls(self, parent):
        ctrl = tk.LabelFrame(
            parent, text="  CONTROLS  ",
            bg=CLR["panel"], fg=CLR["accent"],
            font=FONT_TITLE, bd=1, relief="flat",
            highlightbackground=CLR["border"],
            highlightthickness=1,
        )
        ctrl.pack(fill="x", pady=(0, 8))
        inner = tk.Frame(ctrl, bg=CLR["panel"])
        inner.pack(padx=12, pady=10, fill="x")
        tk.Button(
            inner, text="Safety Algorithm Check",
            command=self._run_safety,
            bg=CLR["safe"], fg="white",
            font=("Segoe UI Semibold", 10),
            relief="flat", cursor="hand2",
            padx=10, pady=7, width=28,
        ).pack(fill="x", pady=(0, 6))
        tk.Frame(inner, bg=CLR["border"], height=1).pack(fill="x", pady=6)
        tk.Label(inner, text="Request Resource for a Process",
                 bg=CLR["panel"], fg=CLR["yellow"],
                 font=("Segoe UI Semibold", 10)).pack(anchor="w")
        row1 = tk.Frame(inner, bg=CLR["panel"])
        row1.pack(fill="x", pady=(6, 4))
        tk.Label(row1, text="Process:",
                 bg=CLR["panel"], fg=CLR["text"], font=FONT_LABEL).pack(side="left")
        self.proc_var = tk.StringVar()
        self.proc_combo = ttk.Combobox(
            row1, textvariable=self.proc_var,
            state="readonly", width=6,
            font=FONT_MONO,
        )
        self.proc_combo.pack(side="left", padx=(6, 0))
        self._style_combobox()
        tk.Label(inner, text="Request (comma-separated):",
                 bg=CLR["panel"], fg=CLR["text"], font=FONT_LABEL).pack(anchor="w")
        self.req_var = tk.StringVar()
        tk.Entry(
            inner, textvariable=self.req_var,
            bg=CLR["entry_bg"], fg=CLR["entry_fg"],
            insertbackground=CLR["accent"],
            relief="flat", font=FONT_MONO,
        ).pack(fill="x", pady=(2, 8))
        tk.Button(
            inner, text="Submit Request",
            command=self._request_,
            bg=CLR["yellow"], fg=CLR["bg"],
            font=("Segoe UI Semibold", 10),
            relief="flat", cursor="hand2",
            padx=10, pady=7,
        ).pack(fill="x")
        tk.Frame(inner, bg=CLR["border"], height=1).pack(fill="x", pady=8)
        tk.Button(
            inner, text="Reset",
            command=self._reset,
            bg=CLR["entry_bg"], fg=CLR["text_dim"],
            font=("Segoe UI", 10),
            relief="flat", cursor="hand2",
            padx=10, pady=5,
        ).pack(fill="x")

    def _build_log(self, parent):
        log_frame = tk.LabelFrame(
            parent, text="  CONSOLE / LOG  ",
            bg=CLR["panel"], fg=CLR["accent"],
            font=FONT_TITLE, bd=1, relief="flat",
            highlightbackground=CLR["border"],
            highlightthickness=1,
        )
        log_frame.pack(fill="both", expand=True)
        tk.Button(
            log_frame, text="Clear Log",
            command=self._delete_log,
            bg=CLR["panel"], fg=CLR["text_dim"],
            font=("Segoe UI", 8), relief="flat",
            cursor="hand2",
        ).pack(anchor="ne", padx=4, pady=2)
        self.log_text = tk.Text(
            log_frame,
            bg=CLR["log_bg"], fg=CLR["log_fg"],
            font=("Consolas", 9),
            relief="flat", wrap="word",
            state="disabled",
            padx=8, pady=4,
        )
        self.log_text.pack(fill="both", expand=True, padx=4, pady=(0, 6))
        sb = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        self.log_text.tag_config("ok",   foreground="#7ee787")
        self.log_text.tag_config("err",  foreground="#f85149")
        self.log_text.tag_config("warn", foreground="#e3b341")
        self.log_text.tag_config("info", foreground="#79c0ff")
        self.log_text.tag_config("head", foreground="#ffa657",
                                 font=("Consolas", 9, "bold"))

    def _style_combobox(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "TCombobox",
            fieldbackground=CLR["entry_bg"],
            background=CLR["entry_bg"],
            foreground=CLR["entry_fg"],
            arrowcolor=CLR["accent"],
            bordercolor=CLR["border"],
            lightcolor=CLR["border"],
            darkcolor=CLR["border"],
        )

    def _create_table(self):
        try:
            n = int(self.n_var.get())
            m = int(self.m_var.get())
            assert 1 <= n <= 15 and 1 <= m <= 10
        except Exception:
            messagebox.showerror(
                "Data Error",
                "n and m must be positive integers.\nn ∈ [1, 15], m ∈ [1, 10]"
            )
            return
        self.n, self.m = n, m
        for w in self.table_frame.winfo_children():
            w.destroy()
        self.avail_entries = []
        self.max_entries   = [[] for _ in range(n)]
        self.alloc_entries = [[] for _ in range(n)]
        self.need_labels   = [[] for _ in range(n)]
        canvas = tk.Canvas(self.table_frame, bg=CLR["bg"],
                           highlightthickness=0)
        vscroll = ttk.Scrollbar(self.table_frame, orient="vertical",
                                command=canvas.yview)
        canvas.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        scroll_frame = tk.Frame(canvas, bg=CLR["bg"])
        canvas_window = canvas.create_window((0, 0), window=scroll_frame,
                                             anchor="nw")

        def _on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        scroll_frame.bind("<Configure>", _on_configure)

        def _on_canvas_resize(event):
            canvas.itemconfig(canvas_window, width=event.width)
        canvas.bind("<Configure>", _on_canvas_resize)
        col_labels = [f"R{j}" for j in range(m)]
        self._create_table_available(scroll_frame, col_labels)
        tables_row = tk.Frame(scroll_frame, bg=CLR["bg"])
        tables_row.pack(fill="both", expand=True, pady=(8, 0))
        self._create_table_matrix(tables_row, "Max", col_labels,
                                  self.max_entries, editable=True, side="left")
        self._create_table_matrix(tables_row, "Allocation", col_labels,
                                  self.alloc_entries, editable=True, side="left")
        self._create_table_matrix(tables_row, "Need = (Max − Alloc)",
                                  col_labels,
                                  self.need_labels, editable=False, side="left")
        self._bind_need_update()
        self.proc_combo["values"] = [f"P{i}" for i in range(n)]
        if n > 0:
            self.proc_combo.current(0)
        self._log("head", f"{'─'*50}\n")
        self._log("info", f"  Created tables: {n} processes, {m} resource types.\n")
        self._log("head", f"{'─'*50}\n")

    def _create_table_available(self, parent, col_labels):
        frame = tk.LabelFrame(
            parent, text="  Available (Idle Resources)  ",
            bg=CLR["panel"], fg=CLR["accent2"],
            font=FONT_TITLE, bd=1, relief="flat",
            highlightbackground=CLR["border"],
            highlightthickness=1,
        )
        frame.pack(fill="x", pady=(0, 4))
        inner = tk.Frame(frame, bg=CLR["panel"])
        inner.pack(padx=10, pady=8)
        for j, lbl in enumerate(col_labels):
            tk.Label(inner, text=lbl, bg=CLR["header_bg"],
                     fg=CLR["text_dim"], font=FONT_MONO,
                     width=5, relief="flat").grid(
                row=0, column=j+1, padx=2, pady=2)
        tk.Label(inner, text="Avail", bg=CLR["panel"],
                 fg=CLR["text_dim"], font=FONT_MONO,
                 width=7).grid(row=1, column=0)
        for j in range(self.m):
            e = tk.Entry(inner, width=5, justify="center",
                         bg=CLR["entry_bg"], fg=CLR["entry_fg"],
                         insertbackground=CLR["accent"],
                         relief="flat", font=FONT_MONO)
            e.insert(0, "0")
            e.grid(row=1, column=j+1, padx=2, pady=2)
            self.avail_entries.append(e)

    def _create_table_matrix(self, parent, title, col_labels,
                             entry_store, editable=True, side="left"):
        color = {
            "Max"                     : CLR["accent"],
            "Allocation"              : CLR["yellow"],
            "Need  (= Max − Alloc)"   : "#d2a8ff",
        }.get(title, CLR["text"])
        frame = tk.LabelFrame(
            parent, text=f"  {title}  ",
            bg=CLR["panel"], fg=color,
            font=FONT_TITLE, bd=1, relief="flat",
            highlightbackground=CLR["border"],
            highlightthickness=1,
        )
        frame.pack(side=side, padx=(0, 6), pady=(0, 4), fill="y")
        inner = tk.Frame(frame, bg=CLR["panel"])
        inner.pack(padx=10, pady=8)
        tk.Label(inner, text="", bg=CLR["panel"], width=5).grid(row=0, column=0)
        for j, lbl in enumerate(col_labels):
            tk.Label(inner, text=lbl, bg=CLR["header_bg"],
                     fg=CLR["text_dim"], font=FONT_MONO,
                     width=5, relief="flat").grid(
                row=0, column=j+1, padx=2, pady=2)
        for i in range(self.n):
            tk.Label(inner, text=f"P{i}",
                     bg=CLR["panel"], fg=CLR["text_dim"],
                     font=FONT_MONO, width=4).grid(row=i+1, column=0)
            for j in range(self.m):
                if editable:
                    widget = tk.Entry(
                        inner, width=5, justify="center",
                        bg=CLR["entry_bg"], fg=CLR["entry_fg"],
                        insertbackground=CLR["accent"],
                        relief="flat", font=FONT_MONO,
                    )
                    widget.insert(0, "0")
                    widget.grid(row=i+1, column=j+1, padx=2, pady=2)
                    entry_store[i].append(widget)
                else:
                    widget = tk.Label(
                        inner, text="0", width=5,
                        bg=CLR["entry_bg"], fg="#d2a8ff",
                        font=FONT_MONO, relief="flat",
                    )
                    widget.grid(row=i+1, column=j+1, padx=2, pady=2)
                    entry_store[i].append(widget)

    def _bind_need_update(self):
        def update(*_):
            self._update_need_labels()
        for i in range(self.n):
            for j in range(self.m):
                self.max_entries[i][j].bind("<KeyRelease>", update)
                self.alloc_entries[i][j].bind("<KeyRelease>", update)

    def _update_need_labels(self):
        for i in range(self.n):
            for j in range(self.m):
                try:
                    mx = int(self.max_entries[i][j].get())
                    al = int(self.alloc_entries[i][j].get())
                    self.need_labels[i][j].config(text=str(mx - al))
                except ValueError:
                    self.need_labels[i][j].config(text="?")

    def _read_data_(self):
        if not self.avail_entries:
            messagebox.showwarning("Table not created",
                                   "Please click 'Create Input Table' first.")
            return False
        avail = []
        for j, e in enumerate(self.avail_entries):
            val = e.get().strip()
            if not val.lstrip("-").isdigit() or int(val) < 0:
                messagebox.showerror(
                    "Data Error",
                    f"Available[R{j}] = '{val}' is invalid."
                )
                return False
            avail.append(int(val))
        max_m = []
        alloc = []
        for i in range(self.n):
            row_max = []
            row_alloc = []
            for j in range(self.m):
                for name, entries, row in [
                    ("Max", self.max_entries, row_max),
                    ("Allocation", self.alloc_entries, row_alloc),
                ]:
                    val = entries[i][j].get().strip()
                    if not val.lstrip("-").isdigit() or int(val) < 0:
                        messagebox.showerror(
                            "Data Error",
                            f"{name}[P{i}][R{j}] = '{val}' is invalid."
                        )
                        return False
                    row.append(int(val))
            max_m.append(row_max)
            alloc.append(row_alloc)
        for i in range(self.n):
            for j in range(self.m):
                need_val = max_m[i][j] - alloc[i][j]
                if need_val < 0:
                    messagebox.showerror(
                        "LLogic Error",
                        f"Need[P{i}][R{j}] = Max - Alloc = "
                        f"{max_m[i][j]} - {alloc[i][j]} = {need_val} < 0\n"
                        f"Allocation must not exceed Max."
                    )
                    return False
        self.available  = avail
        self.max_matrix = max_m
        self.allocation = alloc
        self.need       = compute_need(max_m, alloc)
        return True

    def _update_table_from_data_(self):
        for j in range(self.m):
            self.avail_entries[j].delete(0, tk.END)
            self.avail_entries[j].insert(0, str(self.available[j]))
        for i in range(self.n):
            for j in range(self.m):
                self.alloc_entries[i][j].delete(0, tk.END)
                self.alloc_entries[i][j].insert(0, str(self.allocation[i][j]))
                self.need_labels[i][j].config(text=str(self.need[i][j]))

    def _run_safety(self):
        if not self._read_data_():
            return
        self._log("head",
                  f"\n{'═'*50}\n"
                  f"  Safety Algorithm\n"
                  f"{'═'*50}\n")
        self._log("info",
                  f"  Available  = {self.available}\n"
                  f"  Allocation = {self.allocation}\n"
                  f"  Max        = {self.max_matrix}\n"
                  f"  Need       = {self.need}\n\n")
        is_safe, sequence = run_safety_check(
            self.available, self.allocation, self.need,
            log_cb=lambda msg: self._log_auto(msg)
        )
        self._log("head", f"\n{'─'*50}\n")
        if is_safe:
            self._log("ok",
                      f"  RESULT: SYSTEM IS SAFE\n"
                      f"  Safe Sequence: {' → '.join('P'+str(p) for p in sequence)}\n")
        else:
            self._log("err",
                      "  RESULT: DEADLOCK DETECTED!\n"
                      "  System is NOT in a safe state.\n")
        self._log("head", f"{'═'*50}\n")

    def _request_(self):
        if not self._read_data_():
            return
        proc_str = self.proc_var.get()
        if not proc_str:
            messagebox.showwarning("No Process Selected", "Please select a process.")
            return
        proc_idx = int(proc_str[1:])
        req_str = self.req_var.get().strip()
        try:
            request = [int(x.strip()) for x in req_str.replace(" ", ",").split(",")
                       if x.strip()]
            assert len(request) == self.m
            assert all(v >= 0 for v in request)
        except Exception:
            messagebox.showerror(
                "Input Error",
                f"Request must be {self.m} non-negative integers, "
                f"separated by commas.\nExample: 1, 0, 2"
            )
            return
        self._log("head",
                  f"\n{'═'*50}\n"
                  f"  Submit Resource Request\n"
                  f"{'═'*50}\n")
        success, new_avail, new_alloc, new_need, seq = handle_request(
            proc_idx, request,
            self.available, self.allocation, self.need,
            log_cb=lambda msg: self._log_auto(msg)
        )
        self._log("head", f"\n{'─'*50}\n")
        if success:
            self._log("ok",
                      f"  Allocation successful for P{proc_idx}.\n"
                      f"  Safe Sequence: {' → '.join('P'+str(p) for p in seq)}\n")
            # Update the system state
            self.available  = new_avail
            self.allocation = new_alloc
            self.need       = new_need
            self._update_table_from_data_()
        else:
            self._log("err",
                      f"  Request REJECTED. State remains unchanged.\n")
        self._log("head", f"{'═'*50}\n")

    def _reset(self):
        for w in self.table_frame.winfo_children():
            w.destroy()
        self.placeholder = tk.Label(
            self.table_frame,
            text='Enter n and m then click "Create Input Table"',
            bg=CLR["bg"], fg=CLR["text_dim"],
            font=("Segoe UI", 12),
        )
        self.placeholder.pack(expand=True)
        self.avail_entries = []
        self.max_entries   = []
        self.alloc_entries = []
        self.need_labels   = []
        self.n = self.m = 0
        self.proc_combo["values"] = []
        self._log("warn", "\n  Reset completed. System is back to its original state.\n")

    def _log(self, tag: str, msg: str):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg, tag)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _log_auto(self, msg: str):
        if any(c in msg for c in ("✔", "✅", "GRANTED", "ACCEPTED")):
            tag = "ok"
        elif any(c in msg for c in ("❌", "DEADLOCK", "BLOCKED", "ERROR", "DENIED")):
            tag = "err"
        elif any(c in msg for c in ("⚠️", "⏳", "ROLLBACK", "🔄")):
            tag = "warn"
        elif any(c in msg for c in ("▶", "Step", "Init", "Simul", "Running")):
            tag = "info"
        else:
            tag = "info"
        self._log(tag, msg + "\n" if not msg.endswith("\n") else msg)

    def _delete_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")

if __name__ == "__main__":
    app = BankerApp()
    app.mainloop()
