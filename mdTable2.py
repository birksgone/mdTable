import tkinter as tk
from tkinter import ttk
import pyperclip
import re
import csv
import io

def markdown_to_tsv_text(md_text):
    """MarkdownテーブルのテキストをTSVテキストに変換（簡易）"""
    lines = md_text.strip().split('\n')
    tsv_lines = []

    # 区切り整形
    data_lines = [line for line in lines if not re.match(r'^\|\s*[-:=]+\s*\|', line.strip())]

    for line in data_lines:
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]

        output = io.StringIO()
        writer = csv.writer(output, delimiter='\t')
        writer.writerow(cells)
        tsv_lines.append(output.getvalue().strip())

    return '\n'.join(tsv_lines)

def csv_text_to_markdown(csv_text, delimiter=','):
    """CSV/TSVテキストをMarkdownテーブルに変換（簡易） - 区切り文字を指定可能に"""
    input_csv = io.StringIO(csv_text.strip())
    reader = csv.reader(input_csv, delimiter=delimiter)
    data = list(reader)

    if not data:
        return ""

    # 最大列数チェック
    max_cols = max(len(row) for row in data) if data else 0

    # ヘッダー調整
    header = (data[0] + [''] * max_cols)[:max_cols] if data else []
    data_rows = [(row + [''] * max_cols)[:max_cols] for row in data[1:]] if len(data) > 1 else []

    num_cols = len(header)

    # 列幅調整
    col_widths = [len(h) for h in header]
    for row in data_rows:
        for j in range(num_cols):
             cell_str = str(row[j]) if row[j] is not None else ''
             col_widths[j] = max(col_widths[j], len(cell_str))

    # ヘッダー行生成
    header_padded = [header[i].ljust(col_widths[i]) for i in range(num_cols)]
    header_md = "| " + " | ".join(header_padded) + " |"

    # 区切り行生成
    separator_parts = [":-" + "-" * (col_widths[i]) for i in range(num_cols)]
    separator_md = "|" + "|".join(separator_parts) + "|"

    # データ行生成
    md_lines = [header_md, separator_md]
    for row in data_rows:
        row_padded = [str(row[i]).ljust(col_widths[i]) if row[i] is not None else ' '.ljust(col_widths[i]) for i in range(num_cols)]
        data_md = "| " + " | ".join(row_padded) + " |"
        md_lines.append(data_md)

    return '\n'.join(md_lines)

# --- テーブルフォーマット判定 ---
def detect_format(text):
    """テキストの内容からフォーマットを判定（簡易）"""
    text = text.strip()
    if not text:
        return "empty"

    is_markdown = '|' in text and re.search(r'^\|\s*[-:=]+\s*\|', text, re.M)
    has_tabs = '\t' in text
    has_commas = ',' in text

    if is_markdown:
        return "markdown"
    elif has_tabs and not is_markdown:
        return "tsv"
    elif has_commas and not is_markdown and not has_tabs:
        return "csv"
    else:
        return "unknown"

# --- tkinter ---

class TableConverterApp:
    def __init__(self, root):
        self.root = root
        root.title("テーブル変換ツール (tkinter)")

        # --- レイアウト ---
        frame = ttk.Frame(root, padding="10")
        frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # ラベル
        self.info_label = ttk.Label(frame, text="Markdown | Googleシートのテーブルをペースト。\n自動変換してクリップボードに入るよ。")
        self.info_label.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=5)

        # 入力エリア
        self.text_edit = tk.Text(frame, wrap="word", width=30, height=4)
        self.text_edit.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))

        # ステータス表示
        self.status_label = ttk.Label(frame, text="待機中...")
        self.status_label.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=5)

        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(1, weight=1)

        # --- イベント ---
        self.text_edit.bind("<KeyRelease>", self.on_text_changed)


    def on_text_changed(self, event=None): 
        """テキストエリアハンドラ"""
        input_text = self.text_edit.get("1.0", "end-1c")
        self.status_label.config(text="処理中...")

        if not input_text.strip():
            self.status_label.config(text="テキストを貼り付けてください。")
            return

        try:
            format = detect_format(input_text)
            output_text = ""
            message = ""
            delimiter = ','

            if format == "markdown":
                output_text = markdown_to_tsv_text(input_text)
                message = "Markdown -> TSV 変換完了。クリップボードにコピーしました。"
            elif format == "tsv":
                delimiter = '\t'
                output_text = csv_text_to_markdown(input_text, delimiter=delimiter)
                message = "TSV -> Markdown 変換完了。クリップボードにコピーしました。"
            elif format == "csv":
                delimiter = ','
                output_text = csv_text_to_markdown(input_text, delimiter=delimiter)
                message = "CSV -> Markdown 変換完了。クリップボードにコピーしました。"
            else:
                message = "テーブル形式を認識できませんでした（Markdown, TSV, CSVのいずれかである必要があります）。"

            if format != "unknown" and format != "empty" and output_text:
                # クリップボードにコピー
                pyperclip.copy(output_text)
            elif format != "unknown" and format != "empty" and not output_text:
                 message += " (ただし、変換結果が空でした)"

        except Exception as e:
            message = f"変換エラーが発生しました: {e}"
            # print(f"エラー: {e}") # デバッグ用

        self.status_label.config(text=message) # ステータス更新


if __name__ == "__main__":
    root = tk.Tk() # メインウィンドウの作成
    app = TableConverterApp(root) # アプリケーションクラスのインスタンス作成
    root.mainloop() # イベントループの開始