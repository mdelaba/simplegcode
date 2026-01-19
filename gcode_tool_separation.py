import sys
import re
import os

def parse_and_split(filepath):
    # Prevent re-processing files that are already inside a 'gcode' folder
    # or look like they have already been split (contain _T#_)
    if re.search(r'_T\d+_', os.path.basename(filepath)):
        return

    print(f"Reading: {filepath}")
    
    with open(filepath, 'r') as f:
        lines = f.readlines()

    header_lines = []
    first_tool_idx = -1
    t_pattern = re.compile(r'^T\d+', re.IGNORECASE)

    for i, line in enumerate(lines):
        if t_pattern.match(line.strip()):
            first_tool_idx = i
            break
        header_lines.append(line)

    if first_tool_idx == -1:
        return

    current_tool_lines = []
    current_tool_num = None
    current_tool_size = None

    i = first_tool_idx
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        t_match = t_pattern.match(stripped)

        if t_match:
            if current_tool_num is not None:
                save_file(filepath, current_tool_num, current_tool_size, header_lines, current_tool_lines)

            current_tool_num = re.search(r'\d+', t_match.group(0)).group(0)
            current_tool_lines = []
            current_tool_size = "unknown"

            for lookahead in lines[i:i+20]:
                size_match = re.search(r'(?:drill size|mill diameter)\s+([\d\.]+[a-zA-Z]*)', lookahead, re.IGNORECASE)
                if size_match:
                    current_tool_size = size_match.group(1)
                    break
        else:
            if re.match(r'^M0?6\b', stripped) or \
               re.match(r'^M0?[01]\b', stripped) or \
               re.match(r'^M0?5\b', stripped) or \
               re.match(r'^\(MSG.*(?:Change tool|drill size|mill diameter)', stripped, re.IGNORECASE):
                pass
            elif re.match(r'^G0?4\b', stripped):
                p_val = re.search(r'P\s*([\d\.]+)', stripped)
                if p_val and float(p_val.group(1)) > 0:
                    pass 
                else:
                    current_tool_lines.append(line)
            else:
                current_tool_lines.append(line)

        i += 1

    if current_tool_num is not None:
        save_file(filepath, current_tool_num, current_tool_size, header_lines, current_tool_lines)

def save_file(original_path, tool_num, tool_size, header, body):
    # 1. Identify where to save
    # We want a 'gcode' folder inside the directory of the original file
    parent_dir = os.path.dirname(original_path)
    output_dir = os.path.join(parent_dir, "gcode")
    
    # 2. Create the folder if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # 3. Construct the new filename
    base_name = os.path.splitext(os.path.basename(original_path))[0]
    out_name = f"{base_name}_T{tool_num}_{tool_size}.ngc"
    out_path = os.path.join(output_dir, out_name)

    # 4. Clean the tail (remove M2/M30/M9)
    end_pattern = re.compile(r'^(M0?2|M30|M0?9)\b')
    while body:
        last_line = body[-1].strip()
        if not last_line:
            body.pop()
            continue
        if end_pattern.match(last_line):
            body.pop()
            continue
        break

    # 5. Add Custom Footer
    footer = [
        "\n(Postamble: Return to Home)\n",
        "M5\n",
        "G00 Z20\n",
        "G00 X0 Y0\n",
        "M9\n",
        "M2\n"
    ]

    with open(out_path, 'w') as f:
        f.writelines(header + body + footer)
    
    print(f"  -> Generated: {out_path}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(1)

    input_path = sys.argv[1]

    if os.path.isfile(input_path):
        parse_and_split(input_path)
    elif os.path.isdir(input_path):
        # Only grab .ngc files in the root of the folder, ignoring subfolders (like 'gcode')
        # to prevent recursive loops if run multiple times.
        ngc_files = [
            f for f in os.listdir(input_path) 
            if f.lower().endswith('.ngc') and os.path.isfile(os.path.join(input_path, f))
        ]
        for f in ngc_files:
            full_path = os.path.join(input_path, f)
            parse_and_split(full_path)
