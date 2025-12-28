import os

# 🔁 Thay đường dẫn thư mục lớn nhất ở đây
root_folder = r"E:\xampp\htdocs\salesaholicsdeals"
output_file = 'content_of_code_files.txt'

# ✨ DANH SÁCH CÁC ĐUÔI FILE CODE CẦN LẤY
# Bạn có thể thêm hoặc bớt các đuôi file trong danh sách này
CODE_EXTENSIONS = (
    '.php',
)


# 🚫 DANH SÁCH CÁC THƯ MỤC CẦN BỎ QUA
# Thêm tên các thư mục bạn không muốn quét vào đây (ví dụ: thư viện, file build)
EXCLUDE_DIRS = {
    'node_modules',  # Thư viện JavaScript/Node.js
    'vendor',        # Thư viện PHP (Composer)
    '.git',          # Thư mục của Git
    'cache',         # Thư mục cache
    'data',          # Bỏ qua thư mục chứa dữ liệu
    # Thêm các thư mục khác cần bỏ qua ở đây
}

# 🚫 DANH SÁCH CÁC TỆP CỤ THỂ CẦN BỎ QUA
# Thêm tên các file bạn không muốn quét vào đây
EXCLUDE_FILES = {
    'telegram_feed.json',
    # Thêm các file log hoặc dữ liệu khác ở đây
}


with open(output_file, 'w', encoding='utf-8') as out:
    print(f"Bắt đầu quét thư mục: {root_folder}")
    file_count = 0
    for dirpath, dirnames, filenames in os.walk(root_folder):
        # Loại bỏ các thư mục trong danh sách EXCLUDE_DIRS để os.walk không đi vào
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]

        # Bỏ qua thư mục gốc (chỉ xử lý thư mục con)
        if os.path.abspath(dirpath) == os.path.abspath(root_folder):
            continue
        
        for filename in filenames:
            # Bỏ qua các file nằm trong danh sách EXCLUDE_FILES
            if filename in EXCLUDE_FILES:
                continue

            # Kiểm tra xem đuôi file có nằm trong danh sách CODE_EXTENSIONS không
            # Chuyển tên file về chữ thường để việc so sánh không phân biệt hoa/thường
            if filename.lower().endswith(CODE_EXTENSIONS):
                file_path = os.path.join(dirpath, filename)
                
                try:
                    # Thêm errors='ignore' để bỏ qua các ký tự không hợp lệ
                    # mà không làm dừng script
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        file_count += 1
                except Exception as e:
                    content = f"[Không thể đọc file: {e}]"

                # Ghi thông tin và nội dung file vào file output
                out.write(f"{'='*80}\n")
                out.write(f"📄 File: {os.path.abspath(file_path)}\n")
                out.write(f"{'-'*80}\n")
                out.write(content + '\n\n')

print(f"\n✅ Hoàn thành! Đã ghi nội dung của {file_count} file code vào: {output_file}")



