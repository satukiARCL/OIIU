import customtkinter as ctk
from tkinter import ttk
import subprocess
import threading
import os

class RcloneManager(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Rclone Drive Manager Pro")
        self.geometry("900x700")

        # --- ステータス表示 ---
        self.status_frame = ctk.CTkFrame(self)
        self.status_frame.pack(pady=10, padx=20, fill="x")

        self.status_label1 = ctk.CTkLabel(self.status_frame, text="Drive 1: 確認中...", text_color="gray")
        self.status_label1.grid(row=0, column=0, padx=20)
        
        self.btn_refresh = ctk.CTkButton(self.status_frame, text="再読み込み/ログイン", command=self.check_login_status)
        self.btn_refresh.grid(row=0, column=1, padx=20)

        # --- フォルダツリー ---
        self.tree_label = ctk.CTkLabel(self, text="Drive 1 のフォルダ階層 (ダブルクリックで展開)")
        self.tree_label.pack()

        self.tree = ttk.Treeview(self, columns=("full_path"), show="tree")
        self.tree.pack(pady=10, padx=20, fill="both", expand=True)
        
        # 展開イベントのバインド
        self.tree.bind("<<TreeviewOpen>>", self.on_tree_open)
        # 選択イベントのバインド
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # --- ログ表示 ---
        self.log_text = ctk.CTkTextbox(self, height=150)
        self.log_text.pack(pady=10, padx=20, fill="x")

        self.check_login_status()

    def log(self, message):
        self.log_text.insert("end", f"> {message}\n")
        self.log_text.see("end")

    def check_login_status(self):
        """ログイン状態を確認し、ルートフォルダを表示"""
        try:
            result = subprocess.check_output(["rclone", "listremotes"], text=True, encoding='utf-8')
            if "gdrive1:" in result:
                self.status_label1.configure(text="Drive 1: ログイン済", text_color="green")
                self.load_root_folders()
            else:
                self.log("Drive 1 (gdrive1:) が見つかりません。'rclone config' で作成してください。")
        except Exception as e:
            self.log(f"エラー: {e}")

    def load_root_folders(self):
        """一番上の階層を読み込む"""
        for i in self.tree.get_children():
            self.tree.delete(i)
        self.log("ルートフォルダを読み込み中...")
        self.fetch_folders("gdrive1:", "", "")

    def fetch_folders(self, remote, relative_path, parent_node):
        """rcloneからフォルダを取得してTreeに追加"""
        def task():
            try:
                # パスの末尾を調整
                target = f"{remote}{relative_path}"
                self.log(f"読み込み中: {target}")
                
                # --dirs-only でフォルダのみ、--fast-list は環境により不安定なため基本は使わない
                cmd = ["rclone", "lsf", "--dirs-only", target]
                output = subprocess.check_output(cmd, text=True, encoding='utf-8').splitlines()

                for folder_name in output:
                    # rclone lsf の結果は 'folder/' のように末尾スラッシュが付くので除去
                    clean_name = folder_name.strip("/")
                    full_rel_path = f"{relative_path}{clean_name}/"
                    
                    # ツリーに追加 (valuesにフルパスを保存)
                    node = self.tree.insert(parent_node, "end", text=clean_name, values=(full_rel_path,))
                    
                    # 子がある可能性を示すためにダミーを挿入
                    self.tree.insert(node, "end", text="(読み込み中...)", tags=("dummy",))
                
                self.log(f"完了: {len(output)}個のフォルダが見つかりました")
            except Exception as e:
                self.log(f"取得失敗: {e}")

        threading.Thread(target=task, daemon=True).start()

    def on_tree_open(self, event):
        """フォルダが開かれたときに中身を読み込む"""
        item_id = self.tree.focus()
        item_values = self.tree.item(item_id, "values")
        
        if not item_values:
            return

        rel_path = item_values[0]
        
        # すでに読み込み済みか（ダミーがあるか）チェック
        children = self.tree.get_children(item_id)
        has_dummy = any("dummy" in self.tree.item(c, "tags") for c in children)

        if has_dummy:
            # ダミーを消去
            for c in children:
                self.tree.delete(c)
            # 子フォルダを読み込み
            self.fetch_folders("gdrive1:", rel_path, item_id)

    def on_select(self, event):
        item_id = self.tree.focus()
        path = self.tree.item(item_id, "values")[0]
        self.log(f"選択中: {path}")

if __name__ == "__main__":
    app = RcloneManager()
    app.mainloop()