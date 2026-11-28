# Đặc tả & Xác thực Golden Model Hamming SEC-DED (13,8) — Dạng Hệ Thống Tách Riêng (W4 & W5)

Tài liệu này chốt đặc tả tối ưu cho đi dây schematic CMOS (90 nm, Cadence Virtuoso) theo dạng hệ thống tách riêng **`cw[12:0] = {data[7:0], parity[4:0]}`**, kèm ma trận kiểm tra chẵn lẻ $H$ ($5 \times 13$), hệ phương trình logic mức cổng đã xác thực vét cạn 100% và kết quả độ phủ lỗi lý thuyết (Bảng C) phục vụ bàn giao cho khối Encoder (Ngân – M4), Decoder (Nhân – M3) và Error Injection (Uyên – M5).

## 1. Bố cục bus 13-bit dạng hệ thống (`{data[7:0], parity[4:0]}`)

Bus từ mã tách gọn thành 2 nhóm liền mạch — 8 bit dữ liệu ở nửa cao `cw[12:5]` và 5 bit chẵn lẻ ở nửa thấp `cw[4:0]` — dùng chuẩn **Even Parity** (Chẵn lẻ chẵn):

| Chỉ số bus `cw[k]` | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | 0 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tín hiệu** | $d_7$ | $d_6$ | $d_5$ | $d_4$ | $d_3$ | $d_2$ | $d_1$ | $d_0$ | $p_{\text{ov}}$ | $p_8$ | $p_4$ | $p_2$ | $p_1$ |
| **Nhóm bus** | Data | Data | Data | Data | Data | Data | Data | Data | Parity | Parity | Parity | Parity | Parity |
| **Mã Syndrome ($S$)** | 12 (`1100`) | 11 (`1011`) | 10 (`1010`) | 9 (`1001`) | 7 (`0111`) | 6 (`0110`) | 5 (`0101`) | 3 (`0011`) | 0 (`0000`) | 8 (`1000`) | 4 (`0100`) | 2 (`0010`) | 1 (`0001`) |

**Ưu điểm thực tế khi vẽ schematic:**
- Khối **Encoder** truyền thẳng `data[7:0]` sang `cw[12:5]` không qua cổng logic nào, chỉ cần đi dây song song cho 5 cây XOR sinh `parity[4:0]`.
- Khối **Mode MUX** ở chế độ `RAW` lấy trực tiếp `rx_cw[12:5]` làm `data_out[7:0]` mà không cần tách/đan dây.
- Khối **Decoder** chỉ cần xây dựng **8 bộ giải mã vị trí lỗi + 8 cổng XOR2 sửa bit** cho riêng `data[7:0]` (tiết kiệm 5 bộ giải mã và 5 cổng XOR2 so với việc sửa cả 5 bit parity vốn không đưa ra ngõ ra).

## 2. Ma trận kiểm tra chẵn lẻ $H$ ($5 \times 13$) trên $\text{GF}(2)$

| Hàng Syndrome | $d_7$ (`12`) | $d_6$ (`11`) | $d_5$ (`10`) | $d_4$ (`9`) | $d_3$ (`8`) | $d_2$ (`7`) | $d_1$ (`6`) | $d_0$ (`5`) | $p_{\text{ov}}$ (`4`) | $p_8$ (`3`) | $p_4$ (`2`) | $p_2$ (`1`) | $p_1$ (`0`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$s_0$ ($s_1$)** | 0 | 1 | 0 | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1 |
| **$s_1$ ($s_2$)** | 0 | 1 | 1 | 0 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| **$s_2$ ($s_4$)** | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| **$s_3$ ($s_8$)** | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| **$s_{\text{ov}}$** | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

## 3. Hệ phương trình phần cứng mức cổng đã xác thực

### 3.1. Bộ mã hóa (Encoder — Ngân M4)

- `cw[12:5] = data[7:0]` (đi dây thẳng)
- `cw[0]` ($p_1$) $= d_0 \oplus d_1 \oplus d_3 \oplus d_4 \oplus d_6$ (5 ngõ vào, độ sâu 3 tầng XOR2)
- `cw[1]` ($p_2$) $= d_0 \oplus d_2 \oplus d_3 \oplus d_5 \oplus d_6$ (5 ngõ vào, độ sâu 3 tầng XOR2)
- `cw[2]` ($p_4$) $= d_1 \oplus d_2 \oplus d_3 \oplus d_7$ (4 ngõ vào, độ sâu 2 tầng XOR2)
- `cw[3]` ($p_8$) $= d_4 \oplus d_5 \oplus d_6 \oplus d_7$ (4 ngõ vào, độ sâu 2 tầng XOR2)
- `cw[4]` ($p_{\text{ov}}$) $= d_0 \oplus d_1 \oplus d_2 \oplus d_4 \oplus d_5 \oplus d_7$ (6 ngõ vào song song, độ sâu 3 tầng XOR2 — bỏ độ trễ nối tiếp sau $p_1..p_8$)

### 3.2. Bộ giải mã, Sửa bit & Logic cờ lỗi (Decoder — Nhân M3)

**1) Cây Syndrome (`s[3:0]`, `s_ov`):**
- $s_0 = p_1 \oplus d_0 \oplus d_1 \oplus d_3 \oplus d_4 \oplus d_6$ (6 ngõ vào, 3 tầng XOR2)
- $s_1 = p_2 \oplus d_0 \oplus d_2 \oplus d_3 \oplus d_5 \oplus d_6$ (6 ngõ vào, 3 tầng XOR2)
- $s_2 = p_4 \oplus d_1 \oplus d_2 \oplus d_3 \oplus d_7$ (5 ngõ vào, 3 tầng XOR2)
- $s_3 = p_8 \oplus d_4 \oplus d_5 \oplus d_6 \oplus d_7$ (5 ngõ vào, 3 tầng XOR2)
- $s_{\text{ov}} = \bigoplus_{k=0}^{12} \text{cw}[k]$ (cây XOR cân bằng 13 ngõ vào, 4 tầng XOR2)

**2) Giải mã vị trí lỗi & Sửa bit (chỉ cần 8 nhánh cho `data[7:0]`):**
- $\text{corr}_{d0} = s_{\text{ov}} \cdot \overline{s_3}\cdot\overline{s_2}\cdot s_1\cdot s_0$ (`S = 0011`)
- $\text{corr}_{d1} = s_{\text{ov}} \cdot \overline{s_3}\cdot s_2\cdot\overline{s_1}\cdot s_0$ (`S = 0101`)
- $\text{corr}_{d2} = s_{\text{ov}} \cdot \overline{s_3}\cdot s_2\cdot s_1\cdot\overline{s_0}$ (`S = 0110`)
- $\text{corr}_{d3} = s_{\text{ov}} \cdot \overline{s_3}\cdot s_2\cdot s_1\cdot s_0$ (`S = 0111`)
- $\text{corr}_{d4} = s_{\text{ov}} \cdot s_3\cdot\overline{s_2}\cdot\overline{s_1}\cdot s_0$ (`S = 1001`)
- $\text{corr}_{d5} = s_{\text{ov}} \cdot s_3\cdot\overline{s_2}\cdot s_1\cdot\overline{s_0}$ (`S = 1010`)
- $\text{corr}_{d6} = s_{\text{ov}} \cdot s_3\cdot\overline{s_2}\cdot s_1\cdot s_0$ (`S = 1011`)
- $\text{corr}_{d7} = s_{\text{ov}} \cdot s_3\cdot s_2\cdot\overline{s_1}\cdot\overline{s_0}$ (`S = 1100`)
- Ngõ ra sửa lỗi: $d_{\text{out}}[i] = d_{\text{rx}}[i] \oplus \text{corr}_{di}$ với $i \in \{0..7\}$.

**3) Logic cờ lỗi tối giản bằng cổng CMOS cơ bản (INV, NAND, NOR):**
- $s_{\text{nz}} = s_3 + s_2 + s_1 + s_0$ (khác 0)
- $s_{\text{oor}} = s_3 \cdot s_2 \cdot (s_1 + s_0)$ (phát hiện syndrome ngoài miền $S \in \{13, 14, 15\}$)
- $\text{sec\_flag} = s_{\text{ov}} \cdot \overline{s_{\text{oor}}}$
- $\text{ded\_flag} = (\overline{s_{\text{ov}}} \cdot s_{\text{nz}}) + (s_{\text{ov}} \cdot s_{\text{oor}})$
- $\text{err\_flag} = s_{\text{ov}} + s_{\text{nz}}$

## 4. Bảng chọn chế độ (Mode MUX — Khoa M1)

| `mode[1:0]` | Tên chế độ | Ngõ ra `data_out[7:0]` | Cờ lỗi (`sec`, `ded`, `err`) |
| :---: | :--- | :--- | :--- |
| `00` | `BYPASS` | `data_in[7:0]` (truyền thẳng, bỏ qua Error Injection & EDAC) | `0, 0, 0` |
| `01` | `RAW` | `rx_cw[12:5]` (`data_in ^ err_mask[12:5]`, không sửa lỗi) | `0, 0, 0` |
| `10` | `CODEC` | Ngõ ra Decoder với `err_mask = 0` (tắt Error Injection) | Hoạt động (kỳ vọng `0, 0, 0`) |
| `11` | `PROTECTED` | Ngõ ra Decoder sau Error Injection đầy đủ | Hoạt động đầy đủ |

## 5. Kết quả kiểm chứng vét cạn (Bảng C lý thuyết — Toàn bộ 256 mẫu 8-bit)

| Loại lỗi / So sánh | Tổng số trường hợp | Kết quả Golden Model | Tỉ lệ |
| :--- | :---: | :--- | :---: |
| Không lỗi (0-bit) | 256 | 256/256 thỏa $H \cdot \text{cw}^T = 0$, `data_out == data_in` | 100.00% |
| Lỗi 1-bit (SEC) | 3,328 | 3,328/3,328 sửa đúng hoàn toàn (`sec_flag = 1`, `ded_flag = 0`) | 100.00% |
| Lỗi 2-bit (DED) | 19,968 | 19,968/19,968 phát hiện đúng (`sec_flag = 0`, `ded_flag = 1`) | 100.00% |
| Lỗi 3-bit — Sửa sai (Miscorrection) | 73,216 | 56,320/73,216 bị sửa sai dữ liệu ($S \in [0..12]$) | 76.92% |
| Lỗi 3-bit — Phát hiện ngoài miền (OOR) | 73,216 | 16,896/73,216 phát hiện không sửa được ($S \in [13..15]$) | 23.08% |
| Lỗi 3-bit — Bỏ sót hoàn toàn (Silent miss) | 73,216 | 0/73,216 | 0.00% |
| `RAW` vs. `PROTECTED` (lỗi 1-bit trên `data[7:0]`) | 2,048 | `RAW`: 0/2,048 đúng (0.00%) — `PROTECTED`: 2,048/2,048 đúng (100.00%) | 0% vs. 100% |