import tkinter as tk
from tkinter import ttk
import pyperclip
import csv
import io
import unicodedata

# --- Text Width Calculation ---
def get_east_asian_width_count(text):
    """
    Calculates the visible width of a string, treating full-width characters as 2 and half-width as 1.
    """
    count = 0
    for char in text:
        if unicodedata.east_asian_width(char) in 'FWA':
            count += 2
        else:
            count += 1
    return count

# --- Text Wrapping ---
def wrap_text(text, width):
    """
    Wraps text to a specified width, returning a list of lines.
    """
    lines = []
    current_line = ""
    current_width = 0
    for char in text:
        char_width = get_east_asian_width_count(char)
        if current_width + char_width > width:
            lines.append(current_line)
            current_line = char
            current_width = char_width
        else:
            current_line += char
            current_width += char_width
    if current_line:
        lines.append(current_line)
    return lines if lines else [""]

# --- Core Table Formatting Logic ---
def create_formatted_lines(tsv_text, max_width_per_column, column_spacing, line_padding):
    if not tsv_text.strip():
        return None

    reader = csv.reader(io.StringIO(tsv_text), delimiter='\t')
    data = [row for row in reader if any(field.strip() for field in row)]

    if not data:
        return None

    num_columns = max(len(row) for row in data)
    for row in data:
        while len(row) < num_columns:
            row.append("")

    last_real_column = -1
    for row in data:
        for i in range(len(row) - 1, -1, -1):
            if row[i].strip():
                if i > last_real_column:
                    last_real_column = i
                break
    
    num_columns = last_real_column + 1
    data = [row[:num_columns] for row in data]

    col_widths = [0] * num_columns
    for row in data:
        for i, cell in enumerate(row):
            width = get_east_asian_width_count(cell)
            col_widths[i] = max(col_widths[i], width)

    for i in range(num_columns):
        if col_widths[i] > max_width_per_column:
            col_widths[i] = max_width_per_column

    wrapped_data = []
    for row in data:
        wrapped_row = [wrap_text(cell, col_widths[i]) for i, cell in enumerate(row)]
        wrapped_data.append(wrapped_row)
    
    row_heights = [max(len(cell_lines) for cell_lines in row) for row in wrapped_data]

    output_lines = []
    spacing_str = ' ' * column_spacing
    padding_str = ' ' * line_padding
    
    for i, row in enumerate(wrapped_data):
        for line_num in range(row_heights[i]):
            line_parts = []
            for j, cell_lines in enumerate(row):
                text_part = cell_lines[line_num] if line_num < len(cell_lines) else ""
                width = get_east_asian_width_count(text_part)
                padding = ' ' * (col_widths[j] - width)
                line_parts.append(text_part + padding)
            
            # Add line padding to the start and end of the joined line
            full_line = padding_str + spacing_str.join(line_parts) + padding_str
            output_lines.append(full_line)
            
    return output_lines

# --- Formatting Functions ---
def format_for_discord_inline(lines):
    if lines is None: return ""
    return "\n".join([f"`{line}`" for line in lines])

def format_for_discord_block(lines):
    if lines is None: return ""
    return "```\n" + "\n".join(lines) + "\n```"

# --- Tkinter GUI Application ---
class TableConverterApp:
    def __init__(self, root):
        self.root = root
        self.generated_output = ""
        root.title("Discord Table Formatter")

        frame = ttk.Frame(root, padding="10")
        frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # --- Widget Creation ---
        self.info_label = ttk.Label(frame, text="Paste your table data from Google Sheets below.")
        self.text_edit = tk.Text(frame, wrap="none", width=60, height=12)

        settings_frame = ttk.Frame(frame)
        self.max_width_label = ttk.Label(settings_frame, text="Max column width:")
        self.max_width_var = tk.StringVar(value="35")
        self.max_width_entry = ttk.Entry(settings_frame, textvariable=self.max_width_var, width=5)
        
        # Renamed to "Spacing"
        self.spacing_label = ttk.Label(settings_frame, text="Spacing:")
        self.spacing_var = tk.StringVar(value="2")
        self.spacing_entry = ttk.Entry(settings_frame, textvariable=self.spacing_var, width=5)
        
        # New "Padding" field
        self.padding_label = ttk.Label(settings_frame, text="Padding:")
        self.padding_var = tk.StringVar(value="0")
        self.padding_entry = ttk.Entry(settings_frame, textvariable=self.padding_var, width=5)

        format_frame = ttk.LabelFrame(frame, text="Format Style", padding=(10, 5))
        self.format_var = tk.StringVar(value="block")
        self.radio_inline = ttk.Radiobutton(format_frame, text="Inline code (` `)", variable=self.format_var, value="inline", command=self.process_text_and_update)
        self.radio_block = ttk.Radiobutton(format_frame, text="Code block (```)", variable=self.format_var, value="block", command=self.process_text_and_update)
        
        # Action buttons
        action_frame = ttk.Frame(frame)
        self.copy_button = ttk.Button(action_frame, text="Copy", command=self.copy_to_clipboard)
        self.clear_button = ttk.Button(action_frame, text="Clear", command=self.clear_input)

        self.status_label = ttk.Label(frame, text="Ready...")

        # --- Layout ---
        self.info_label.grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.text_edit.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        settings_frame.grid(row=2, column=0, sticky=tk.W, pady=10)
        self.max_width_label.pack(side=tk.LEFT, padx=(0, 5))
        self.max_width_entry.pack(side=tk.LEFT, padx=(0, 10))
        self.spacing_label.pack(side=tk.LEFT, padx=(0, 5))
        self.spacing_entry.pack(side=tk.LEFT, padx=(0, 10))
        self.padding_label.pack(side=tk.LEFT, padx=(0, 5))
        self.padding_entry.pack(side=tk.LEFT)

        format_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        self.radio_inline.pack(side=tk.LEFT, padx=(0, 20))
        self.radio_block.pack(side=tk.LEFT)

        action_frame.grid(row=4, column=0, sticky=tk.W, pady=(5, 5))
        self.copy_button.pack(side=tk.LEFT, padx=(0, 10))
        self.clear_button.pack(side=tk.LEFT)

        self.status_label.grid(row=5, column=0, sticky=tk.W, pady=(5, 0))

        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        # --- Event Bindings ---
        self.text_edit.bind("<KeyRelease>", self.process_text_and_update)
        self.max_width_var.trace_add("write", self.process_text_and_update)
        self.spacing_var.trace_add("write", self.process_text_and_update)
        self.padding_var.trace_add("write", self.process_text_and_update)

    def process_text_and_update(self, *args):
        input_text = self.text_edit.get("1.0", "end-1c")

        if not input_text.strip():
            self.status_label.config(text="Ready...")
            self.generated_output = ""
            return
        
        try:
            max_width = int(self.max_width_var.get())
            spacing = int(self.spacing_var.get())
            padding = int(self.padding_var.get())
        except (ValueError, TypeError):
            self.status_label.config(text="Error: Settings must be integers.")
            self.generated_output = ""
            return

        self.status_label.config(text="Processing...")
        
        try:
            formatted_lines = create_formatted_lines(input_text, max_width, spacing, padding)
            
            output_format = self.format_var.get()
            if output_format == "inline":
                output_text = format_for_discord_inline(formatted_lines)
            else:
                output_text = format_for_discord_block(formatted_lines)
            
            self.generated_output = output_text
            self.status_label.config(text="Ready to copy.")
                
        except Exception as e:
            self.generated_output = ""
            self.status_label.config(text=f"An error occurred: {e}")

    def copy_to_clipboard(self):
        if self.generated_output:
            pyperclip.copy(self.generated_output)
            self.status_label.config(text="Copied to clipboard!")
        else:
            self.status_label.config(text="Nothing to copy.")

    def clear_input(self):
        self.text_edit.delete("1.0", tk.END)
        self.generated_output = ""
        self.status_label.config(text="Cleared. Ready...")

if __name__ == "__main__":
    root = tk.Tk()
    app = TableConverterApp(root)
    root.mainloop()