import tkinter as tk
from tkinter import ttk # ttkを使うとOSのテーマに近い見た目になるが、ダークモードは別問題
import pyperclip
import re
import csv
import io

# --- 変換関数 (PySide6版からそのまま再利用) ---

def markdown_to_tsv_text(md_text):
    """MarkdownテーブルのテキストをTSVテキストに変換（簡易）"""
    lines = md_text.strip().split('\n')
    tsv_lines = []

    # 区切り行（---や:を含む行）を除外
    data_lines = [line for line in lines if not re.match(r'^\|\s*[-:=]+\s*\|', line.strip())]

    for line in data_lines:
        # 行頭・行末のパイプを除去し、パイプで分割
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]

        # 標準のcsvモジュールを使ってタブ区切りで書き出す
        output = io.StringIO()
        writer = csv.writer(output, delimiter='\t')
        writer.writerow(cells)
        tsv_lines.append(output.getvalue().strip())

    return '\n'.join(tsv_lines)

def csv_text_to_markdown(csv_text, delimiter=','):
    """CSV/TSVテキストをMarkdownテーブルに変換（簡易） - 区切り文字を指定可能に"""
    # 標準のcsvモジュールを使って読み込み - 区切り文字を指定
    input_csv = io.StringIO(csv_text.strip())
    reader = csv.reader(input_csv, delimiter=delimiter)
    data = list(reader)

    if not data:
        return ""

    # 列数が不揃いな行がある場合に対応するため、最大列数を調べる
    max_cols = max(len(row) for row in data) if data else 0

    # ヘッダーとデータ行を最大列数に揃える
    header = (data[0] + [''] * max_cols)[:max_cols] if data else []
    data_rows = [(row + [''] * max_cols)[:max_cols] for row in data[1:]] if len(data) > 1 else []

    num_cols = len(header)

    # 列幅の計算（各列で最も長い文字列の長さに合わせる）
    col_widths = [len(h) for h in header]
    for row in data_rows:
        for j in range(num_cols):
             cell_str = str(row[j]) if row[j] is not None else ''
             col_widths[j] = max(col_widths[j], len(cell_str))

    # ヘッダー行の生成
    header_padded = [header[i].ljust(col_widths[i]) for i in range(num_cols)]
    header_md = "| " + " | ".join(header_padded) + " |"

    # 区切り行の生成（ここでは左寄せで固定）
    separator_parts = [":-" + "-" * (col_widths[i]) for i in range(num_cols)]
    separator_md = "|" + "|".join(separator_parts) + "|"

    # データ行の生成
    md_lines = [header_md, separator_md]
    for row in data_rows:
        row_padded = [str(row[i]).ljust(col_widths[i]) if row[i] is not None else ' '.ljust(col_widths[i]) for i in range(num_cols)]
        data_md = "| " + " | ".join(row_padded) + " |"
        md_lines.append(data_md)

    return '\n'.join(md_lines)

# --- フォーマット判定 (PySide6版からそのまま再利用) ---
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

# --- GUI クラス (tkinter) ---

class TableConverterApp:
    def __init__(self, root):
        self.root = root
        root.title("テーブル変換ツール (tkinter)")

        # --- レイアウト ---
        # ttk.Frame を使うとウィジェットの配置がしやすい
        frame = ttk.Frame(root, padding="10")
        frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S)) # ウィンドウ全体に広がるように

        # 説明ラベル
        self.info_label = ttk.Label(frame, text="Markdown、TSV、またはCSVのテーブルテキストを下のエリアに貼り付けてください。\n自動的に変換され、クリップボードに結果がコピーされます。")
        self.info_label.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=5) # columnspanで2列にまたがる

        # テキスト入力/表示エリア
        # tkinter.Text は複数行テキスト用
        self.text_edit = tk.Text(frame, wrap="word", width=30, height=4) # wrap="word"で単語区切り折り返し
        self.text_edit.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))

        # ステータス表示ラベル
        self.status_label = ttk.Label(frame, text="待機中...")
        self.status_label.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=5)

        # ウィンドウのリサイズ時にウィジェットも追従するように設定
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1) # 2列目も重みをつける
        frame.rowconfigure(1, weight=1) # テキストエリアのある行に重みをつける

        # --- イベントバインディング ---
        # テキストエリアの内容が変更されたときに on_text_changed メソッドを呼び出す
        # <KeyRelease> イベントを使用すると、キーが離されるたびに呼ばれます（ペーストも含む）
        # QKeyEvent.text()とは異なり、KeyEventの情報から直接ペースト内容を取得するのは難しいので、
        # エリア全体のテキストを取得して処理します。
        self.text_edit.bind("<KeyRelease>", self.on_text_changed)

        # ★ ダークモードについて ★
        # tkinterの標準では、OSのダークモードに自動追従したり、簡単に切り替えたりする機能はありません。
        # ウィジェットの背景色や文字色を一つずつ手動で設定する必要があります。
        # 例：self.root.configure(bg='#333')
        # もしくは、ttkthemesのような外部ライブラリを利用する必要があります。
        # このコードでは標準の見た目です。

    def on_text_changed(self, event=None): # bindで呼ばれる際にイベントオブジェクトを受け取るため引数が必要
        """テキストエリアの内容が変更されたときに実行されるハンドラ"""
        # Textウィジェットの全内容を取得
        # "1.0" は1行目の0文字目、"end-1c" は末尾の改行文字を除いた部分
        input_text = self.text_edit.get("1.0", "end-1c")
        self.status_label.config(text="処理中...") # ステータス更新

        if not input_text.strip():
            self.status_label.config(text="テキストを貼り付けてください。")
            return

        try:
            format = detect_format(input_text) # フォーマット判定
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
                # pyperclip を使ってクリップボードにコピー
                pyperclip.copy(output_text)
                # テキストエリアの内容はそのままにする
            elif format != "unknown" and format != "empty" and not output_text:
                 message += " (ただし、変換結果が空でした)"


        except Exception as e:
            message = f"変換エラーが発生しました: {e}"
            print(f"エラー: {e}") # デバッグ用にコンソールにも出力

        self.status_label.config(text=message) # ステータス更新


# --- アプリケーション実行部分 ---

if __name__ == "__main__":
    root = tk.Tk() # メインウィンドウの作成
    app = TableConverterApp(root) # アプリケーションクラスのインスタンス作成
    root.mainloop() # イベントループの開始