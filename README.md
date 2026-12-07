# Phân tích văn phong kinh điển Phật giáo Hán tạng (Stylometry & NLP)

Dự án dùng stylometry (phân tích văn phong định lượng) và NLP để xác định dịch giả
của kinh điển Phật giáo chữ Hán trong Đại Chính tạng (Taishō), lấy dữ liệu từ CBETA.
Ý tưởng chính: mỗi dịch giả có "dấu tay" riêng, thể hiện qua tần suất chữ, n-gram ký
tự và hư từ (虛字). Đo khoảng cách giữa các văn bản bằng Burrows' Delta rồi xem văn
bản nào đứng gần văn bản nào.

Dự án trả lời hai câu hỏi cụ thể:

1. Tái lập Radich (2019): kinh T7 大般涅槃經, Đại Chính tạng ghi là của Pháp Hiển
   (法顯), thực ra có phải do Cầu-na-bạt-đà-la (求那跋陀羅) dịch không?
2. Định danh kinh khuyết danh: kinh T6 般泥洹經 bị ghi là 失譯 (mất tên dịch giả).
   Văn phong của nó gần dịch giả nào nhất?

Ngoài ra còn có phần phân cụm toàn bộ corpus để kiểm chứng độc lập, nhánh SikuBERT
(tuỳ chọn) để so sánh ngữ nghĩa, và phần đối chiếu với gói R `stylo` (tuỳ chọn).


## Kết quả chính

Các số dưới đây lấy từ thư mục `results/` hiện có trong repo.

- Tái lập Radich (`results/replication_report.md`): T0007 được gán cho
  求那跋陀羅, khớp kết luận của Radich (agreement 100%). Độ chính xác trên 11 văn
  bản là 81,82%, vượt ngưỡng 0,7 đã đặt trước, nên gate PASS. Hai văn bản tham chiếu
  của Pháp Hiển (T0376, T0745) bị gán nhầm sang 求那跋陀羅.
- Kinh khuyết danh T0006 (`results/unknown_attribution.md`): trên cả ba trục đặc
  trưng (XUZI, STYLE, NGRAM), ứng viên gần nhất đều là 白法祖. Trên trục hư từ, Δ
  trung bình là 0,571, cách ứng viên thứ hai (支謙) 0,2825. T0005 là văn bản
  Bạch Pháp Tổ duy nhất (n=1) và là bản dịch song song T0006: đây chỉ là bằng
  chứng nội văn gợi ý, không thể xác nhận người dịch.
- Độ nhạy XUZI (`results/chunk_sensitivity.json`): chia khối 3.000/5.000 ký tự,
  dịch điểm bắt đầu nửa khối, T0005 gần hơn trung bình hai văn bản Chi Khiêm ở
  mọi khối T0006 được giữ. Khoảng bootstrap theo khối chỉ có điều kiện theo các
  văn bản này; không phải p-value về tác quyền hay phương sai giữa tác phẩm.
- Phân cụm toàn corpus (`results/clustering_summary.md`): 22 văn bản, ARI khôi
  phục dịch giả là 0,292 (0,339 nếu chỉ tính dịch giả có từ 2 văn bản trở lên).
  Mức này chỉ ở tầm trung bình, nhưng hàng xóm gần nhất của T0006 là T0005_白法祖 và
  của T0007 là T0189_求那跋陀羅, khớp với hai phân tích chuyên biệt ở trên.

Phần so sánh với các nghiên cứu trước (Radich 2019, Hung et al. 2010, Bingenheimer
et al. 2017, Park 2008, Lu et al. 2025…), điểm mới, giới hạn và tài liệu tham khảo
nằm trong báo cáo Word `docs/Bao_cao_ket_luan_so_sanh.docx`.


## Corpus

Có 22 văn bản XML TEI từ CBETA trong `data/raw/`, sau khi làm sạch nằm ở
`data/clean/`. Danh sách đầy đủ, gồm số ký tự và số gaiji, xem
`results/corpus_manifest.csv`.

| Dịch giả | Văn bản |
|---|---|
| 求那跋陀羅 Guṇabhadra (劉宋) | T0099, T0120, T0189, T0271, T0462, T0670 |
| 法顯 Pháp Hiển (東晉) | T0007 (đang tranh luận), T0376, T0745, T1425 (共佛陀跋陀羅), T2085 (傳記) |
| 竺法護 Trúc Pháp Hộ (西晉) | T0186, T0263, T0398 |
| 鳩摩羅什 Cưu-ma-la-thập (後秦/姚秦) | T0235, T0262, T0475 |
| 支謙 Chi Khiêm (吳) | T0225, T0474 |
| 白法祖 Bạch Pháp Tổ (西晉) | T0005 |
| 維祇難等 | T0210 法句經 |
| 失譯 (khuyết danh) | T0006 般泥洹經 |

T0005, T0006, T0007 là ba bản dịch khác nhau của kinh Đại Bát Niết-bàn
(Mahāparinirvāṇa). Đây là bộ ba mà Radich phân tích.

Từ điển phụ trợ nằm trong `data/dict/`:

- `xuzi_function_words.txt`: danh sách hư từ dùng làm đặc trưng văn phong.
- `ddb_terms.txt`: thuật ngữ Phật học (theo DDB), dùng để lọc n-gram mang nội dung
  ra khỏi bộ đánh dấu.


## Phương pháp

1. Tiền xử lý (`src/preprocess/`): parse XML TEI của CBETA, bỏ chú thích và dị bản
   (`<note>`, `<rdg>`), đếm gaiji, lấy metadata (số T, dịch giả, triều đại, tên kinh), rồi chỉ giữ chữ Hán.
2. Trích đặc trưng (`src/features/`):
   - n-gram ký tự 2–4 (top 5000, lọc thuật ngữ DDB),
   - MFW: 500 chữ thường gặp nhất,
   - tần suất hư từ (xuzi).
   Sau đó chuẩn hoá z-score thành ma trận đặc trưng.
3. Phân tích (`src/analysis/`): tính Burrows' Delta (khoảng cách Manhattan trên
   z-score), chạy PCA, phân cụm phân cấp Ward rồi đo ARI. Gán dịch giả bằng Δ trung
   bình tới từng nhóm ứng viên.
4. Tái lập (`src/replication/`): ca nghiên cứu Radich được khai báo và đăng ký trước
   trong `config/replication_radich.json`, gồm corpus tham chiếu, ground truth và
   ngưỡng chấp nhận.

Một bài học quan trọng: n-gram thô bị nhiễu bởi chủ đề. T0007 và T0376 là cùng một
bộ kinh Niết-bàn, nên các n-gram nội dung chung kéo T0007 về phía Pháp Hiển. Vì vậy
phần tái lập và phần định danh ưu tiên các đặc trưng ít phụ thuộc chủ đề hơn
(MFW + hư từ). Trục NGRAM chỉ được giữ lại để đối chiếu.

Các tham số (khoảng n-gram, top-k, số MFW, độ đo khoảng cách, model BERT) nằm trong
`config/settings.py`.


## Yêu cầu

- Python 3.11 hoặc 3.12. Hai bản này có đủ wheel cho numpy, scipy và scikit-learn.
  Python 3.9 hệ thống của macOS không dùng được.
- Tuỳ chọn: R và gói `stylo` để đối chiếu chéo.
- Tuỳ chọn: PyTorch và Transformers cho nhánh BERT, cài trong venv riêng.


## Cài đặt

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -U pip
pip install -r requirements.txt    # hoặc requirements.lock.txt để cố định phiên bản
pip install pytest                 # nếu muốn chạy test
```


## Chạy pipeline

Chạy từ thư mục gốc của project, với venv đang được kích hoạt.

```bash
# 1. Tiền xử lý: data/raw/*.xml -> data/clean/*.txt + results/corpus_manifest.csv
python -m src.preprocess.build_corpus            # thêm --keep-punct để giữ ký tự ngoài chữ Hán

# 2. Đặc trưng
python -m src.features.feature_matrix            # -> results/feature_matrix_z.csv
python -m src.features.mfw_extractor             # -> results/mfw_table.csv (dashboard dùng)
python -m src.features.xuzi_frequency            # -> results/xuzi_table.csv
python -m src.features.ngram_markers             # -> results/ngram_markers.csv

# 3. Phân tích
python -m src.analysis.delta                     # -> results/delta_matrix.csv
python -m src.analysis.pca_cluster               # -> pca_coords.csv, pca.png, dendrogram.png, clustering_*.{csv,md}
python -m src.analysis.attribute_anonymous       # định danh T0006 -> unknown_attribution.{md,csv}
python -m src.analysis.chunk_sensitivity          # độ nhạy XUZI -> chunk_sensitivity.json

# 4. Tái lập Radich (T5/T6/T7)
python -m src.replication.run_replication        # -> results/replication_predictions.csv
python -m src.replication.compare_with_radich    # -> replication_report.md, replication_metrics.csv (PASS/FAIL)
```

Repo công khai kèm 22 XML nguồn trong `data/raw/`, 22 văn bản đã làm sạch trong
`data/clean/` và kết quả trong `results/`. Có thể chạy lại pipeline để kiểm tra.
Văn bản CBETA và bản làm sạch chịu điều kiện ghi công, phi thương mại, chia sẻ
tương tự; xem `DATA_LICENSE.md` trước khi sử dụng hay phân phối lại.
Lưu ý `build_corpus` sẽ xoá các file `.txt` cũ trong
`data/clean/` trước khi ghi lại.


## Dashboard

```bash
streamlit run dashboard/app.py     # http://localhost:8501
```

Dashboard chỉ đọc dữ liệu trong `results/`, không tự tính toán. Nó có:

- PCA tương tác, lọc theo dịch giả hoặc theo kinh,
- dendrogram,
- bảng so sánh MFW,
- tab định danh T0006, kèm báo cáo phân cụm.


## Kiểm thử

```bash
pytest -q                          # 35 test (tại thời điểm công bố)
```


## Tuỳ chọn: nhánh BERT

Nhánh này cần venv riêng vì torch khá nặng. Model mặc định là `SIKU-BERT/sikubert`,
xem thêm `BERT_MODELS` trong `config/settings.py`.

```bash
python3.12 -m venv .venv-bert
source .venv-bert/bin/activate
pip install -r requirements.txt -r requirements-bert.txt
python -m src.analysis.bert_embed     # -> results/bert_embeddings.csv
python -m src.analysis.bert_compare   # ARI: BERT vs dịch giả, Delta vs dịch giả, BERT vs Delta
```


## Tuỳ chọn: đối chiếu chéo bằng R `stylo`

```bash
Rscript stylo/delta_pca.R data/clean results     # cần install.packages("stylo")
python -m src.analysis.cross_check_delta         # Spearman rho + tỷ lệ khớp hàng xóm gần nhất, Python vs R
```


## Báo cáo Word

Có thể sinh lại báo cáo kết luận và so sánh. Việc này cần `pip install python-docx`.

```bash
python docs/build_report_docx.py . docs/Bao_cao_ket_luan_so_sanh.docx
```

## Giới hạn đã biết

- Corpus nhỏ: 22 văn bản, và nhiều dịch giả chỉ có 1–2 văn bản. Vì thế ARI phân cụm
  chỉ ở mức trung bình, và kết quả định danh T0006 (白法祖) chỉ dựa trên đúng một văn
  bản tham chiếu là T0005.
- Độ dài văn bản chênh lệch rất lớn, từ khoảng 4 nghìn chữ (T0745) đến khoảng 470
  nghìn chữ (T0099); đã thử lát cắt XUZI nhưng chưa kiểm tra độ nhạy embedding
  SikuBERT, cũng chưa tách triệt để nhiễu do chủ đề và cách đếm hư từ.
- Bộ gold tách từ trong `data/gold/` chưa được gán nhãn. Vì vậy chỉ tiêu độ chính xác
  tách từ trên 95% hiện chưa đo được.


## Nguồn dữ liệu và tài liệu tham khảo chính

- CBETA (Chinese Buddhist Electronic Text Association): văn bản Đại Chính tạng dạng
  XML TEI. Nguồn: https://github.com/cbeta-org/xml-p5 ; điều kiện sử dụng:
  https://cbeta.org/en/copyright (xem thêm `DATA_LICENSE.md`).
- Radich, M. (2019). "Was the Mahāparinirvāṇa-sūtra 大般涅槃經 T7 Translated by
  Faxian?" Hualin International Journal of Buddhist Studies 2.1: 229–279.
- Danh mục đầy đủ có trong `docs/Bao_cao_ket_luan_so_sanh.docx`.
