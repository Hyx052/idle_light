import tkinter as tk
from tkinter import filedialog, messagebox
import sys
import os
import subprocess
import re
import traceback
class ConsoleWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("运行输出控制台")
        self.window.geometry("800x400")
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        font_family = "HarmonyOS Sans SC"
        self.font = (font_family, 10)
        self.text_widget = tk.Text(
            self.window, 
            wrap=tk.WORD, 
            font=self.font, 
            bg="white",       
            fg="#000000",    
            state=tk.DISABLED 
        )
        self._setup_color_tags()
        self.scroll = tk.Scrollbar(self.window, command=self.text_widget.yview)
        self.text_widget.config(yscrollcommand=self.scroll.set)
        self.text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2, pady=2)
        self.scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=2, pady=2)
    def _setup_color_tags(self):
        self.text_widget.tag_configure("normal", foreground="#0000FF")
        self.text_widget.tag_configure("error", foreground="#FF0000")
        self.text_widget.tag_configure("info", foreground="#000000")
    def print(self, text, tag="info"):
        self.text_widget.config(state=tk.NORMAL)  
        self.text_widget.insert(tk.END, text + "\n", tag)
        self.text_widget.see(tk.END)  
        self.text_widget.config(state=tk.DISABLED)  
    def clear(self):
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.delete(1.0, tk.END)
        self.text_widget.config(state=tk.DISABLED)
    def on_close(self):
        self.window.destroy()
class LightIDLE:
    def __init__(self, root):
        self.root = root
        self.root.title("Light IDLE - 轻量Python编辑器")
        self.root.geometry("1000x600")
        self.file_path = None
        self.highlighting = False
        self.console_window = None
        self._init_syntax_rules()
        self._create_menu()      
        self._create_editor()     
        self._setup_highlight_tags()  
        self._bind_events()       
    def _init_syntax_rules(self):
        self.python_keywords = {
            'False', 'None', 'True', 'and', 'as', 'assert', 'async', 'await',
            'break', 'class', 'continue', 'def', 'del', 'elif', 'else', 'except',
            'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is',
            'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return',
            'try', 'while', 'with', 'yield'
        }
        self.python_builtins = {
            'print', 'input', 'len', 'range', 'list', 'dict', 'tuple', 'set',
            'int', 'float', 'str', 'bool', 'open', 'enumerate', 'zip', 'sum',
            'max', 'min', 'abs', 'round', 'type', 'isinstance'
        }
    def _create_menu(self):
        self.menu_bar = tk.Menu(self.root)
        self.file_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.file_menu.add_command(label="新建", command=self.new_file, accelerator="Ctrl+N")
        self.file_menu.add_command(label="打开", command=self.open_file, accelerator="Ctrl+O")
        self.file_menu.add_command(label="保存", command=self.save_file, accelerator="Ctrl+S")
        self.file_menu.add_command(label="另存为", command=self.save_as_file)
        self.file_menu.add_separator()
        self.file_menu.add_command(label="退出", command=self.safe_quit)
        self.menu_bar.add_cascade(label="文件", menu=self.file_menu)
        self.run_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.run_menu.add_command(label="运行代码", command=self.run_code, accelerator="F5")
        self.menu_bar.add_cascade(label="运行", menu=self.run_menu)
        self.help_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.help_menu.add_command(label="关于", command=self.show_about)
        self.menu_bar.add_cascade(label="帮助", menu=self.help_menu)
        self.root.config(menu=self.menu_bar)
    def _create_editor(self):
        self.editor_frame = tk.Frame(self.root)
        self.editor_frame.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
        font_family = "HarmonyOS Sans SC" 
        self.editor_font = (font_family, 12)
        self.editor = tk.Text(
            self.editor_frame, 
            wrap=tk.NONE,          
            font=self.editor_font, 
            bg="#ffffff",          
            undo=True              
        )
        self.editor_scroll_x = tk.Scrollbar(self.editor_frame, orient=tk.HORIZONTAL, command=self.editor.xview)
        self.editor_scroll_y = tk.Scrollbar(self.editor_frame, orient=tk.VERTICAL, command=self.editor.yview)
        self.editor.config(xscrollcommand=self.editor_scroll_x.set, yscrollcommand=self.editor_scroll_y.set)
        self.editor.grid(row=0, column=0, sticky="nsew")
        self.editor_scroll_x.grid(row=1, column=0, sticky="ew")
        self.editor_scroll_y.grid(row=0, column=1, sticky="ns")
        self.editor_frame.grid_rowconfigure(0, weight=1)
        self.editor_frame.grid_columnconfigure(0, weight=1)
    def _setup_highlight_tags(self):
        self.editor.tag_configure("keyword", foreground="#FF7700", font=self.editor_font)
        self.editor.tag_configure("builtin", foreground="#900090", font=self.editor_font)
        self.editor.tag_configure("string", foreground="#00AA00", font=self.editor_font)
        self.editor.tag_configure("comment", foreground="#DD0000", font=self.editor_font)
        self.editor.tag_configure("function_def", foreground="#0000FF", font=self.editor_font)
    def _highlight_line(self, line_num, line):
        in_triple_quote = getattr(self, '_in_triple_quote', False)
        quote_char = getattr(self, '_quote_char', "")
        if in_triple_quote:
            quote_end = line.find(quote_char)
            if quote_end != -1:
                start = f"{line_num+1}.0"
                end = f"{line_num+1}.{quote_end+3}"
                self.editor.tag_add("string", start, end)
                self._in_triple_quote = False
                self._quote_char = ""
                line = line[quote_end+3:]
            else:
                start = f"{line_num+1}.0"
                end = f"{line_num+1}.{len(line)}"
                self.editor.tag_add("string", start, end)
                return
        comment_start = line.find("#")
        if comment_start != -1:
            start = f"{line_num+1}.{comment_start}"
            end = f"{line_num+1}.{len(line)}"
            self.editor.tag_add("comment", start, end)
            line = line[:comment_start]
        triple_quote_match = re.search(r'("""|\'\'\')', line)
        if triple_quote_match:
            self._quote_char = triple_quote_match.group(0)
            quote_start = triple_quote_match.start()
            quote_end = line.find(self._quote_char, quote_start+3)
            if quote_end == -1:
                self._in_triple_quote = True
                start = f"{line_num+1}.{quote_start}"
                end = f"{line_num+1}.{len(line)}"
                self.editor.tag_add("string", start, end)
            else:
                start = f"{line_num+1}.{quote_start}"
                end = f"{line_num+1}.{quote_end+3}"
                self.editor.tag_add("string", start, end)
            line = line[:quote_start] + (line[quote_end+3:] if quote_end != -1 else "")
        for char in ['"', "'"]:
            str_start = 0
            while True:
                str_start = line.find(char, str_start)
                if str_start == -1: break
                if str_start > 0 and line[str_start-1] == "\\":
                    str_start += 1
                    continue
                str_end = line.find(char, str_start+1)
                if str_end == -1: break
                start = f"{line_num+1}.{str_start}"
                end = f"{line_num+1}.{str_end+1}"
                self.editor.tag_add("string", start, end)
                str_start = str_end + 1
        def_match = re.match(r'\s*def\s+([a-zA-Z_]\w*)\s*\(', line)
        if def_match:
            func_name = def_match.group(1)
            start_col = def_match.start(1)
            end_col = def_match.end(1)
            start = f"{line_num+1}.{start_col}"
            end = f"{line_num+1}.{end_col}"
            self.editor.tag_add("function_def", start, end)
        words = re.findall(r'\b[a-zA-Z_]\w*\b', line)
        for word in words:
            if word in self.python_keywords:
                for match in re.finditer(r'\b' + re.escape(word) + r'\b', line):
                    start = f"{line_num+1}.{match.start()}"
                    end = f"{line_num+1}.{match.end()}"
                    self.editor.tag_add("keyword", start, end)
            elif word in self.python_builtins:
                for match in re.finditer(r'\b' + re.escape(word) + r'\b', line):
                    start = f"{line_num+1}.{match.start()}"
                    end = f"{line_num+1}.{match.end()}"
                    self.editor.tag_add("builtin", start, end)
    def highlight_all(self):
        if self.highlighting: return
        self.highlighting = True
        for tag in ["keyword", "builtin", "string", "comment", "function_def"]:
            self.editor.tag_remove(tag, "1.0", tk.END)
        self._in_triple_quote = False
        self._quote_char = ""
        text = self.editor.get("1.0", tk.END)
        lines = text.split("\n")
        for line_num, line in enumerate(lines):
            self._highlight_line(line_num, line)
        self.highlighting = False
    def _bind_events(self):
        self.root.bind("<Control-n>", lambda e: self.new_file())
        self.root.bind("<Control-o>", lambda e: self.open_file())
        self.root.bind("<Control-s>", lambda e: self.save_file())
        self.root.bind("<F5>", lambda e: self.run_code())
        self.editor.bind("<Tab>", lambda e: self.insert_tab())
        self.editor.bind("<Control-z>", lambda e: self.editor.edit_undo())
        self.editor.bind("<Control-y>", lambda e: self.editor.edit_redo())
        self.editor.bind("<KeyRelease>", lambda e: self.root.after(100, self.highlight_all))
        self.editor.bind("<<FileLoaded>>", lambda e: self.highlight_all())
    def new_file(self):
        if self.editor.get(1.0, tk.END).strip():
            if messagebox.askyesno("提示", "当前有未保存的内容，是否放弃并新建？"):
                self.editor.delete(1.0, tk.END)
                self.file_path = None
                self.root.title("Light IDLE - 轻量Python编辑器")
                self.highlight_all()
        else:
            self.editor.delete(1.0, tk.END)
            self.file_path = None
            self.root.title("Light IDLE - 轻量Python编辑器")

    def open_file(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Python文件", "*.py"), ("所有文件", "*.*")],
            title="打开文件"
        )
        if file_path:
            try:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except UnicodeDecodeError:
                    with open(file_path, "r", encoding=sys.getdefaultencoding()) as f:
                        content = f.read()
                
                self.editor.delete(1.0, tk.END)
                self.editor.insert(1.0, content)
                self.file_path = file_path
                self.root.title(f"Light IDLE - {file_path}")
                self.editor.event_generate("<<FileLoaded>>")
            except Exception as e:
                messagebox.showerror("错误", f"打开文件失败：{str(e)}")
    def save_file(self):
        if self.file_path:
            try:
                content = self.editor.get(1.0, tk.END)
                with open(self.file_path, "w", encoding="utf-8") as f:
                    f.write(content)
            except Exception as e:
                messagebox.showerror("错误", f"保存文件失败：{str(e)}")
        else:
            self.save_as_file()
    def save_as_file(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".py",
            filetypes=[("Python文件", "*.py"), ("所有文件", "*.*")],
            title="另存为"
        )
        if file_path:
            try:
                content = self.editor.get(1.0, tk.END)
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.file_path = file_path
                self.root.title(f"Light IDLE - {file_path}")
                return True
            except Exception as e:
                messagebox.showerror("错误", f"保存文件失败：{str(e)}")
                return False
        return False
    def safe_quit(self):
        if self.editor.get(1.0, tk.END).strip():
            if messagebox.askyesno("提示", "当前有未保存的内容，是否退出？"):
                self.root.quit()
        else:
            self.root.quit()
    def insert_tab(self):
        self.editor.insert(tk.INSERT, "    ")
        return "break"
    def run_code(self):
        if self.console_window:
            self.console_window.window.destroy()
        self.console_window = ConsoleWindow(self.root)
        self.console_window.clear()
        self._console_print("🔍 开始执行运行流程...", "info")      
        code = self.editor.get(1.0, tk.END).strip()
        if not code:
            self._console_print("❌ 错误：没有可运行的代码！", "error")
            messagebox.showwarning("提示", "没有可运行的代码！")
            return
        self._console_print("💾 检查文件保存状态...", "info")
        if not self.file_path:
            self._console_print("⚠️ 未检测到保存路径，需要先保存文件！", "info")
            save_success = self.save_as_file()
            if not save_success:
                self._console_print("❌ 文件保存失败，终止运行！", "error")
                return
            self._console_print(f"✅ 文件已保存至：{self.file_path}", "info")
        else:
            self.save_file()
            self._console_print(f"✅ 已保存最新修改至：{self.file_path}", "info")
        self._console_print("\n▶️ 开始运行代码...", "info")
        python_exe = sys.executable
        self._console_print(f"运行命令：{python_exe} {self.file_path}", "info")
        self._console_print("="*60, "info")
        try:
            encoding = "gbk" if os.name == "nt" else "utf-8"
            result = subprocess.run(
                [python_exe, self.file_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding=encoding,
            )
            if result.stdout:
                self._console_print("✅ 运行输出：", "info")
                self._console_print(result.stdout, "normal")  
            if result.stderr:
                self._console_print("\n❌ 错误信息：", "info")
                self._console_print(result.stderr, "error")    
            self._console_print(f"\n" + "="*60, "info")
            self._console_print(f"📊 运行结束 - 退出码：{result.returncode}（0=成功，非0=失败）", "info")
        except Exception as e:
            self._console_print(f"\n❌ 错误：运行过程异常 - {str(e)}", "error")
    def _console_print(self, text, tag="info"):        
        if self.console_window:
            self.console_window.print(text, tag)
    def show_about(self):       
        messagebox.showinfo(
            "关于 Light IDLE",
            "Light IDLE - 轻量级Python编辑器 v2.3\n"
            "核心特性：\n"
            "1. Python语法高亮（关键字/函数/字符串/注释）\n"
            "2. 点击运行先弹出白色背景控制台，再执行流程\n"
            "3. 控制台输出区分颜色：正常输出蓝色，报错红色\n"
            "4. 运行前强制保存，调用python.exe独立运行\n"
            "5. 快捷键：F5运行 | Ctrl+S保存 | Ctrl+Z撤销"
        )
if __name__ == "__main__":
    try:
        root = tk.Tk()
        root.iconbitmap("idle_light.ico")
        app = LightIDLE(root)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("启动失败", f"程序启动出错：\n{traceback.format_exc()}")