#!/usr/bin/env python3
# compile_translations.py - Compiles NVDA addon .po files to binary .mo files.
# Uses only standard library with zero external dependencies.

import os
import sys
import struct
import array

def generate_mo(messages):
    """
    Generates the binary content for a .mo file from a dictionary of messages.
    messages: dict of {bytes_msgid: bytes_msgstr}
    """
    # The keys (msgids) must be sorted in the .mo file
    keys = sorted(messages.keys())
    offsets = []
    ids = b''
    strs = b''

    for id in keys:
        # Each string is NUL terminated; the NUL does not count into the size.
        offsets.append((len(ids), len(id), len(strs), len(messages[id])))
        ids += id + b'\0'
        strs += messages[id] + b'\0'

    # The header is 7 32-bit unsigned integers (28 bytes)
    # 0: magic, 1: revision, 2: num_strings, 3: orig_table_offset, 
    # 4: trans_table_offset, 5: hash_table_size, 6: hash_table_offset
    
    nstrings = len(keys)
    keystart = 7 * 4
    valuestart = keystart + nstrings * 8
    koffsets = []
    voffsets = []
    
    # Calculate absolute offsets for the string data
    # String data starts after both the key and value index tables
    data_start = valuestart + nstrings * 8
    
    for o_idx, o_len, t_idx, t_len in offsets:
        koffsets += [o_len, data_start + o_idx]
        voffsets += [t_len, data_start + len(ids) + t_idx]

    # Build the final binary output
    output = struct.pack('<Iiiiiii',
                         0x950412de,     # Magic number
                         0,              # Revision
                         nstrings,       # Number of strings
                         keystart,       # Offset of original strings table
                         valuestart,     # Offset of translation strings table
                         0, 0            # Hash table size and offset
                        )
    
    output += array.array('i', koffsets).tobytes()
    output += array.array('i', voffsets).tobytes()
    output += ids
    output += strs
    return output

def parse_po(filename):
    """
    A simple .po parser that handles msgid, msgstr, and multi-line strings.
    Returns {msgid_str: msgstr_str}
    """
    messages = {}
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    msgid = None
    msgstr = None
    in_msgid = False
    in_msgstr = False

    for line_num, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        
        if line.startswith('msgid '):
            if msgid is not None and msgstr is not None:
                messages[msgid] = msgstr
            # Parse the start of msgid
            content = line[6:].strip()
            if content.startswith('"') and content.endswith('"'):
                msgid = content[1:-1]
            else:
                msgid = ""
            msgstr = None
            in_msgid = True
            in_msgstr = False
        elif line.startswith('msgstr '):
            content = line[7:].strip()
            if content.startswith('"') and content.endswith('"'):
                msgstr = content[1:-1]
            else:
                msgstr = ""
            in_msgid = False
            in_msgstr = True
        elif line.startswith('"') and line.endswith('"'):
            content = line[1:-1]
            if in_msgid:
                msgid += content
            elif in_msgstr:
                msgstr += content
            else:
                print(f"Warning: orphaned string literal on line {line_num}: {line}")
        else:
            print(f"Warning: unrecognized line {line_num}: {line}")

    if msgid is not None and msgstr is not None:
        messages[msgid] = msgstr

    # Process escapes
    final_messages = {}
    for k, v in messages.items():
        try:
            # Replace common escapes
            k_clean = k.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"').replace('\\\\', '\\')
            v_clean = v.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"').replace('\\\\', '\\')
            if k_clean == "" or v_clean: # Keep metadata block (empty msgid) and non-empty translations
                final_messages[k_clean] = v_clean
        except Exception as e:
            print(f"Error unescaping {repr(k)} / {repr(v)}: {e}")

    return final_messages

def compile_all():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    locale_dir = os.path.join(base_dir, "addonFiles", "locale")
    if not os.path.exists(locale_dir):
        print(f"Locale directory {locale_dir} does not exist.")
        return

    po_files = []
    for root, dirs, files in os.walk(locale_dir):
        for file in files:
            if file.endswith(".po"):
                po_files.append(os.path.join(root, file))

    if not po_files:
        print("No .po files found to compile.")
        return

    for po_file in po_files:
        mo_file = po_file[:-3] + ".mo"
        print(f"Compiling {po_file} -> {mo_file}...")
        try:
            messages = parse_po(po_file)
            # Encode messages keys and values to UTF-8 bytes for generate_mo
            encoded_messages = {k.encode('utf-8'): v.encode('utf-8') for k, v in messages.items()}
            mo_data = generate_mo(encoded_messages)
            with open(mo_file, 'wb') as f:
                f.write(mo_data)
            print(f"Successfully compiled {po_file}")
        except Exception as e:
            print(f"Failed to compile {po_file}: {e}")
            sys.exit(1)

if __name__ == '__main__':
    compile_all()
