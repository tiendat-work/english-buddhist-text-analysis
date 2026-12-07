# Nguồn gốc và điều kiện sử dụng dữ liệu CBETA

- `data/raw/`: 22 bản XML TEI P5 thuộc Đại Chính tạng (Taishō, ký hiệu T), do CBETA phát hành tại https://github.com/cbeta-org/xml-p5. Các bản XML được giữ nguyên phần `teiHeader`, gồm ghi công, điều kiện sử dụng và ngày phát hành của từng tệp; xem trường `publicationStmt/date` của chính tệp để biết phiên bản. Thời điểm của các tệp trong bộ dữ liệu không nhất thiết giống nhau.
- `data/clean/`: 22 bản trích xuất/phái sinh từ XML tương ứng bằng `src/preprocess/build_corpus.py`. Quy trình bỏ chú giải, dị bản và ký tự không phải chữ Hán để phân tích tần suất; do đó bản làm sạch **không** thay thế bản XML gốc hoặc bảo toàn đầy đủ văn bản TEI.
- `results/`: các số liệu và hình phân tích tạo từ corpus nói trên. Mọi diễn giải và lỗi phân tích thuộc trách nhiệm của dự án này, không phải CBETA.

Nguồn ghi công: Comprehensive Buddhist Electronic Text Archive Foundation (CBETA), bản điện tử *Taishō Shinshū Daizōkyō*, https://cbeta.org/ và https://github.com/cbeta-org/xml-p5. Thông báo bản quyền và điều kiện phân phối chính thức: https://cbeta.org/en/copyright. Theo thông báo đó, nhóm Taishō quyển 1–85 được phát hành theo **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)**, trừ những tài liệu có chỉ dẫn riêng; chỉ được sử dụng phi lợi nhuận, phải ghi công và kèm thông báo này cùng thông tin phiên bản khi phân phối lại. Dữ liệu đã làm sạch là bản xử lý/phái sinh; việc công bố không biến dữ liệu CBETA thành dữ liệu tự do dùng cho mục đích thương mại. Xem điều kiện đầy đủ tại liên kết trên trước khi tái sử dụng.

Không có giấy phép phần mềm nào được cấp cho mã nguồn chỉ qua thông báo dữ liệu này.
