import sys
import re
import os

def parse_and_split(filepath):
    # Prevent re-processing files that appear to be already split (contain _T#_)
    if re.search(r'_T\d+_', os.path.basename(filepath)):
        return

    print(f"Reading: {filepath}")
    
    with open(filepath, 'r') as f:
        lines = f.readlines()

    # 1. Capture Header (Everything before the first T command)
    header_lines = []
    first_tool_idx = -1
    t_pattern = re.compile(r'^T\d+', re.IGNORECASE)

    for i, line in enumerate(lines):
        if t_pattern.match(line.strip()):
            first_tool_idx = i
            break
        header_lines.append(line)

    if first_tool_idx == -1:
        print(f"  -> Skipped (No tool changes): {os.path.basename(filepath)}")
        return

    # 2. Process the file tool by tool
    current_tool_lines = []
    current_tool_num = None
    current_tool_size = None

    i = first_tool_idx
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        t_match = t_pattern.match(stripped)

        if t_match:
            # -- NEW TOOL DETECTED --
            if current_tool_num is not None:
                save_file(filepath, current_tool_num, current_tool_size, header_lines, current_tool_lines)

            # Extract tool number
            current_tool_num = re.search(r'\d+', t_match.group(0)).group(0)
            current_tool_lines = []
            current_tool_size = "unknown"

            # Look ahead for tool size in comments
            for lookahead in lines[i:i+20]:
                size_match = re.search(r'(?:drill size|mill diameter)\s+([\d\.]+[a-zA-Z]*)', lookahead, re.IGNORECASE)
                if size_match:
                    current_tool_size = size_match.group(1)
                    break
            
            # Note: We do NOT add the 'T' line to the new file (removing tool change command)
        
        else:
            # -- FILTERING LOGIC --
            # Remove M6 (Change), M0/M1 (Stop), M5 (Spindle Stop - added back in footer)
            # Remove MSG comments regarding tool change
            if re.match(r'^M0?6\b', stripped) or \
               re.match(r'^M0?[01]\b', stripped) or \
               re.match(r'^M0?5\b', stripped) or \
               re.match(r'^\(MSG.*(?:Change tool|drill size|mill diameter)', stripped, re.IGNORECASE):
                pass
            
            # Remove G04 P > 0 (Wait for spindle), keep G04 P0 (Path smoothing)
            elif re.match(r'^G0?4\b', stripped):
                p_val = re.search(r'P\s*([\d\.]+)', stripped)
                if p_val and float(p_val.group(1)) > 0:
                    pass 
                else:
                    current_tool_lines.append(line)
            else:
                current_tool_lines.append(line)

        i += 1

    # 3. Save the very last tool
    if current_tool_num is not None:
        save_file(filepath, current_tool_num, current_tool_size, header_lines, current_tool_lines)

def save_file(original_path, tool_num, tool_size, header, body):
    # Determine Output Directory
    parent_dir = os.path.dirname(original_path)
    
    # If the file is ALREADY in a folder named 'gcode', save it there.
    # Otherwise, create a 'gcode' subfolder.
    if os.path.basename(parent_dir) == 'gcode':
        output_dir = parent_dir
    else:
        output_dir = os.path.join(parent_dir, "gcode")
        os.makedirs(output_dir, exist_ok=True)

    # Construct Filename
    base_name = os.path.splitext(os.path.basename(original_path))[0]
    out_name = f"{base_name}_T{tool_num}_{tool_size}.ngc"
    out_path = os.path.join(output_dir, out_name)

    # -- CLEANING THE TAIL --
    # Remove existing M2, M30, M9 from the captured block so we don't have duplicates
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

    # -- CUSTOM FOOTER --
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
    
    print(f"  -> Generated: {out_name}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 gcode_tool_separation.py <file_or_directory>")
        sys.exit(1)

    input_path = sys.argv[1]

    if os.path.isfile(input_path):
        parse_and_split(input_path)
    
    elif os.path.isdir(input_path):
        # Scan folder for .ngc files
        # Ignore files that already look split to prevent infinite loops if run repeatedly
        ngc_files = [
            f for f in os.listdir(input_path) 
            if f.lower().endswith('.ngc') 
            and not re.search(r'_T\d+_', f)
        ]
        
        if not ngc_files:
            print("No suitable .ngc files found to split.")

        for f in ngc_files:
            full_path = os.path.join(input_path, f)
            parse_and_split(full_path)
    else:
        print(f"Error: '{input_path}' is not a valid file or directory.")
