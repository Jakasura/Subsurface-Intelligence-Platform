import os

# root folder project
root_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform"

# folder yang ingin di-scan, bisa ditambahkan sesuai kebutuhan
scan_folders = ['modules', 'utils']

# list untuk menampung semua file .py
all_py_files = []

for folder in scan_folders:
    folder_path = os.path.join(root_dir, folder)
    for dirpath, dirnames, filenames in os.walk(folder_path):
        for filename in filenames:
            if filename.endswith(".py"):
                # simpan path lengkap
                all_py_files.append(os.path.join(dirpath, filename))

# urutkan
all_py_files.sort()

# simpan ke txt
output_file = os.path.join(root_dir, "all_python_files.txt")
with open(output_file, "w", encoding="utf-8") as f:
    for filepath in all_py_files:
        f.write(filepath + "\n")

print(f"✅ Semua file .py berhasil disimpan di {output_file}")