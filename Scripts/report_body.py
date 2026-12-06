# -*- coding: utf-8 -*-
# Body of the report – executed inside report.py (shares its helpers and RES dict)
c = RES["cells"]; ch = RES["chains"]; chB = RES["chainsB"]; cfgR = RES["cfg"]; blkR = RES.get("blk", {})
cp = RES["sys_cp_TT"]; pv = RES["pvt"]; top = RES.get("sys_vectors_TT") or {}; rnd = RES.get("sys_rand_TT") or {}
mcR = RES.get("mc")
TC = {k: Dz.tcount(k) for k in ["HAM_ENC", "ERR_INJ", "SYN_GEN", "ERR_LOC", "BIT_COR", "FLAG_LOG", "HAM_DEC", "MODE_MUX", "EDAC_TOP",
                                "CFG_BASE", "CFG_PARITY", "CFG_HAM12", "CFG_SECDED"]}
VL = open(W + "/edac/verify_log.txt").read()


def shot(name):
    for ext in (".png", ".jpg"):
        p = os.path.join(SHOT, name + ext)
        if os.path.exists(p): return p
    return os.path.join(SHOT, name + ".png")


# =========================================================================== CHƯƠNG 1
chapter("Tổng quan đề tài và cơ sở lý thuyết")
h2("1.1. Đặt vấn đề và tính cấp thiết")
para("Khi công nghệ CMOS thu nhỏ xuống dưới 100 nm, điện tích tới hạn của một nút nhớ giảm mạnh, nên một hạt alpha hay neutron thứ cấp va chạm vào vùng nghèo của transistor có thể làm lật trạng thái logic mà không gây hư hỏng vĩnh viễn – hiện tượng lỗi mềm (soft error, single event upset). Bên cạnh đó nhiễu nguồn, nhiễu xuyên âm và suy giảm biên độ trên đường truyền dài cũng tạo ra lỗi bit ngẫu nhiên [1], [3]. Với bộ nhớ SRAM, thanh ghi cấu hình và bus dữ liệu trong hệ thống nhúng, ô tô, hàng không, một bit sai có thể dẫn đến hỏng toàn bộ chức năng.")
para("Giải pháp phổ biến và chi phí thấp là mã phát hiện và sửa lỗi (Error Detection And Correction – EDAC). Trong đó mã Hamming mở rộng SEC-DED (Single Error Correction – Double Error Detection) do Hamming đề xuất và được Hsiao tối ưu [5], [6] là lựa chọn tiêu chuẩn cho bộ nhớ ECC: chỉ cần thêm 5 bit kiểm tra cho 8 bit dữ liệu nhưng sửa được mọi lỗi đơn và phát hiện mọi lỗi kép. Tuy nhiên mạch EDAC làm tăng diện tích, công suất và độ trễ của đường dữ liệu, nên việc định lượng các chi phí này (PPA – Power, Performance, Area) ở mức transistor là cần thiết để người thiết kế cân nhắc.")
h2("1.2. Mục tiêu và phạm vi nghiên cứu")
para("Đề tài đặt ra các mục tiêu cụ thể sau:")
bullet("Thiết kế full-custom ở mức transistor toàn bộ hệ thống Hamming SEC-DED (13,8) gồm Encoder, Error Injector lập trình được 1/2/3-bit, Decoder (Syndrome Generator, Error Locator, Bit Corrector, Flag Logic) và Mode MUX bốn chế độ trên Cadence Virtuoso, thư viện gpdk090 (90 nm, VDD danh định 1,2 V).")
bullet("Xây dựng thư viện cell dùng chung INV, BUF, NAND2, NAND3, NOR2, NOR3, MUX2 và ba kiểu XOR (CMOS tĩnh, cổng truyền, transistor thông), đặc tính hóa t_pLH, t_pHL, công suất trung bình, công suất tĩnh và PDP.")
bullet("Kiểm chứng chức năng bằng mô hình chuẩn (golden model) Python qua 8 kịch bản, thống kê tỉ lệ sửa lỗi 1-bit, phát hiện lỗi 2-bit, sửa sai/bỏ sót lỗi 3-bit; so sánh chế độ RAW và PROTECTED.")
bullet("Đánh giá PPA cho bốn cấu hình Baseline, +Parity, +Hamming(12,8), +SEC-DED(13,8); phân tích đường găng, góc PVT và Monte Carlo.")
para("Phạm vi: đánh giá chính ở mức schematic (tiền layout); diện tích được biểu diễn bằng số transistor. Tải ngõ ra chuẩn 10 fF, cạnh tín hiệu vào 50 ps, nhiệt độ 27 °C khi không ghi chú khác.")
h2("1.3. Cơ sở lý thuyết mã Hamming SEC-DED (13,8)")
para("Mã Hamming (12,8) thêm 4 bit chẵn lẻ p1, p2, p4, p8 vào 8 bit dữ liệu; mỗi bit kiểm tra bao phủ các vị trí có bit tương ứng bằng 1 trong chỉ số nhị phân. Ở phía thu, 4 bit syndrome S = (s3 s2 s1 s0) chính là chỉ số của bit bị lỗi nếu chỉ có một lỗi. Thêm một bit chẵn lẻ tổng p_ov phủ toàn bộ từ mã tạo thành mã mở rộng (13,8) có khoảng cách Hamming d_min = 4, đủ để sửa 1 lỗi và phát hiện 2 lỗi [5].")
para("Nhóm dùng dạng hệ thống tách riêng cw[12:0] = {d7..d0, p_ov, p8, p4, p2, p1} để Encoder truyền thẳng dữ liệu và Decoder chỉ cần sửa 8 bit dữ liệu. Ma trận kiểm tra H kích thước 5 × 13 trong Bảng 1.1 được chốt trong mô hình chuẩn của nhóm.")
table("Ma trận kiểm tra chẵn lẻ H (5 × 13) dạng hệ thống, cột theo cw[12] … cw[0]",
      ["Hàng", "d7", "d6", "d5", "d4", "d3", "d2", "d1", "d0", "pov", "p8", "p4", "p2", "p1"],
      [["s0 (s1)", 0, 1, 0, 1, 1, 0, 1, 1, 0, 0, 0, 0, 1], ["s1 (s2)", 0, 1, 1, 0, 1, 1, 0, 1, 0, 0, 0, 1, 0],
       ["s2 (s4)", 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 0, 0], ["s3 (s8)", 1, 1, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0],
       ["s_ov", 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]], size=10)
para("Các phương trình mã hóa: p1 = d0⊕d1⊕d3⊕d4⊕d6; p2 = d0⊕d2⊕d3⊕d5⊕d6; p4 = d1⊕d2⊕d3⊕d7; p8 = d4⊕d5⊕d6⊕d7; p_ov = d0⊕d1⊕d2⊕d4⊕d5⊕d7 (p_ov được tính trực tiếp từ dữ liệu để không nối tiếp sau p1..p8). Quy tắc giải mã: s_ov = 1 và S thuộc tập vị trí hợp lệ → lỗi đơn, sửa bit (SEC); s_ov = 0 và S ≠ 0 → lỗi kép (DED); s_ov = 1 và S ∈ {13, 14, 15} → syndrome ngoài miền, báo DED.")
h2("1.4. Đặc điểm cấu trúc cổng logic CMOS mức transistor")
para("Cổng CMOS tĩnh gồm mạng kéo lên pMOS và mạng kéo xuống nMOS bù nhau, cho mức ra đầy đủ 0/VDD và công suất tĩnh chỉ do dòng rò. Độ trễ được ước lượng theo mô hình RC/logical effort [1]: transistor nối tiếp được tăng độ rộng tương ứng để giữ điện trở tương đương bằng cổng đảo chuẩn. Trong đề tài, cổng đảo đơn vị dùng W_n = 240 nm, W_p = 480 nm, L = 100 nm; NAND2 dùng nMOS 480 nm, NOR2 dùng pMOS 960 nm; NAND3/NOR3 tăng gấp ba ở nhánh nối tiếp.")
para("Logic cổng truyền (TG) dùng cặp nMOS/pMOS song song nên truyền được cả mức 0 và mức 1 nhưng không phục hồi biên độ, độ trễ tăng gần bậc hai khi nối tầng do chuỗi RC. Logic transistor thông chỉ dùng nMOS tiết kiệm transistor nhưng mức cao bị giảm còn khoảng VDD − V_th (có hiệu ứng thân), làm tầng sau dẫn yếu và tốn dòng tĩnh [2], [9]. Ba kiểu XOR này là đối tượng so sánh chính của Bảng B vì cây XOR chiếm phần lớn diện tích và đường găng của mạch EDAC.")

# =========================================================================== CHƯƠNG 2
chapter("Kiến trúc hệ thống và phương pháp thiết kế")
h2("2.1. Đặc tả và kiến trúc top-level")
h3("2.1.1. Sơ đồ khối toàn hệ thống")
para("%s trình bày sơ đồ khối EDAC_TOP. Dữ liệu D[7:0] đi qua Encoder tạo từ mã CW[12:0]; khối ERR_INJ lật các bit được chọn bởi mặt nạ ERR[12:0] để mô phỏng lỗi mềm; Decoder tính syndrome, định vị và sửa bit, đồng thời tạo cờ SEC/DED/ERR; Mode MUX chọn ngõ ra Y[7:0] theo MODE[1:0]. Toàn bộ hệ thống gồm %d transistor." % (nextfig(), TC["EDAC_TOP"]))
figure(FIG + "/diagram_EDAC_TOP_block.png", "Sơ đồ khối hệ thống EDAC Hamming SEC-DED (13,8)")
figure(shot("sch_EDAC_TOP"), "Schematic top-level EDAC_TOP trên Cadence Virtuoso (thư viện EDAC_HAMMING)")
h3("2.1.2. Bốn chế độ hoạt động")
table("Bảng chọn chế độ MODE[1:0]", ["MODE", "Tên", "Ngõ ra Y[7:0]", "Cờ SEC/DED/ERR", "Mục đích"],
      [["00", "BYPASS", "D[7:0]", "0/0/0", "Tham chiếu độ trễ, công suất"], ["01", "RAW", "RX[12:5] (có lỗi, không sửa)", "0/0/0", "Đối chứng với PROTECTED"],
       ["10", "CODEC", "Decoder, ERR bị khóa (EN = 0)", "hoạt động", "Kiểm tra cặp mã hóa–giải mã"], ["11", "PROTECTED", "Decoder sau bơm lỗi", "hoạt động", "Chế độ bảo vệ chính"]],
      widths=[1.5, 2.4, 4.6, 2.6, 4.6])
para("Tín hiệu cho phép bơm lỗi EN = ¬(M1·¬M0) được tạo ngay trong khối ERR_INJ (1 INV + 1 NAND2), nhờ đó chế độ CODEC tự động vô hiệu mặt nạ lỗi và không tạo vòng phụ thuộc tổ hợp giữa MUX và Decoder. Cờ lỗi được AND với M1 nên bằng 0 ở chế độ BYPASS và RAW, đúng với mô hình chuẩn.")
h2("2.2. Thiết kế thư viện cell chuẩn trên Cadence Virtuoso (90 nm)")
para("Mọi cell được mô tả trong một cơ sở dữ liệu thiết kế duy nhất (design.py) để sinh đồng thời netlist Spectre, script SKILL vẽ schematic/symbol trong Virtuoso và mô hình logic phục vụ kiểm chứng. Trước khi mô phỏng analog, bảng chân trị của từng cell được kiểm tra ở mức chuyển mạch (switch-level) trực tiếp từ danh sách transistor: cả 10 cell đều đạt. Kích thước transistor được cho trong Bảng 2.2.")
rows = []
for k in ["INV", "BUF", "NAND2", "NAND3", "NOR2", "NOR3", "MUX2", "XOR_CMOS", "XOR_TG", "XOR_PT"]:
    m = Dz.CELLS[k]["mos"]
    wn = sorted(set(x[6] for x in m if x[1] == "n")); wp = sorted(set(x[6] for x in m if x[1] == "p"))
    rows.append([k, Dz.CELLS[k]["desc"], len(m), "/".join(str(x) for x in wn), "/".join(str(x) for x in wp) or "–"])
table("Thư viện cell: cấu trúc và kích thước (L = 100 nm cho mọi transistor)", ["Cell", "Mô tả", "Số T", "W_n (nm)", "W_p (nm)"], rows,
      widths=[2.3, 7.0, 1.4, 2.6, 2.6], size=10)
for k, nm in [("INV", "cổng đảo INV"), ("BUF", "bộ đệm BUF"), ("NAND2", "cổng NAND2"), ("NAND3", "cổng NAND3"), ("NOR2", "cổng NOR2"), ("NOR3", "cổng NOR3"), ("MUX2", "MUX2 cổng truyền có đệm"),
              ("XOR_CMOS", "XOR CMOS tĩnh 12T"), ("XOR_TG", "XOR cổng truyền 8T"), ("XOR_PT", "XOR transistor thông 6T")]:
    figure(shot("sch_" + k), "Schematic %s (%s) trên Virtuoso" % (k, nm), width=14.5)
figure(shot("sym_cells"), "Symbol các cell của thư viện EDAC_HAMMING", width=14)
h2("2.3. Thiết kế chi tiết các khối con")
h3("2.3.1. Khối mã hóa HAM_ENC")
para("Năm bit chẵn lẻ được tạo bằng các cây XOR2 cân bằng: p1, p2 và p_ov có 5–6 ngõ vào (độ sâu 3 tầng), p4 và p8 có 4 ngõ vào (độ sâu 2 tầng); tổng cộng 19 XOR2 = %d transistor. Dữ liệu cw[12:5] được nối thẳng nên không thêm trễ." % TC["HAM_ENC"])
figure(shot("sch_HAM_ENC"), "Schematic khối HAM_ENC")
figure(shot("viva_blk_HAM_ENC"), "Dạng sóng Spectre khối HAM_ENC trên ViVA")
h3("2.3.2. Khối bơm lỗi điều khiển được ERR_INJ")
para("Mỗi bit từ mã đi qua một XOR2 với tín hiệu e_i = ERR_i · EN (NAND2 + INV). Nhờ mặt nạ 13 bit độc lập, khối có thể bơm đồng thời 1, 2 hoặc 3 bit (hoặc nhiều hơn) ở bất kỳ vị trí dữ liệu hay chẵn lẻ nào. Tổng cộng %d transistor." % TC["ERR_INJ"])
figure(shot("sch_ERR_INJ"), "Schematic khối ERR_INJ")
figure(shot("viva_blk_ERR_INJ"), "Dạng sóng Spectre khối ERR_INJ trên ViVA")
h3("2.3.3. Khối giải mã và sửa lỗi HAM_DEC")
para("%s mô tả cấu trúc Decoder gồm bốn khối con: SYN_GEN (31 XOR2, %d T) tính S3..S0 và s_ov bằng cây cân bằng 13 ngõ vào độ sâu 4; ERR_LOC (%d T) giải mã 8 vị trí dữ liệu bằng hàm AND 5 biến thực hiện bằng NAND3–NAND2–NOR2; BIT_COR gồm 8 XOR2 (%d T); FLAG_LOG (%d T) tạo SNZ = S3+S2+S1+S0, SOOR = S3·S2·(S1+S0), SEC = s_ov·¬SOOR, DED = ¬s_ov·SNZ + s_ov·SOOR và ERR = s_ov + SNZ. Tổng Decoder %d transistor."
     % (nextfig(), TC["SYN_GEN"], TC["ERR_LOC"], TC["BIT_COR"], TC["FLAG_LOG"], TC["HAM_DEC"]))
figure(FIG + "/diagram_HAM_DEC_block.png", "Cấu trúc khối HAM_DEC")
figure(shot("sch_HAM_DEC"), "Schematic khối HAM_DEC trên Virtuoso")
figure(shot("viva_blk_HAM_DEC"), "Dạng sóng Spectre khối HAM_DEC trên ViVA")
figure(shot("sch_SYN_GEN"), "Schematic khối SYN_GEN (cây XOR tạo syndrome)")
figure(shot("sch_ERR_LOC"), "Schematic khối ERR_LOC (bộ định vị lỗi)")
figure(shot("sch_BIT_COR"), "Schematic khối BIT_COR (bộ sửa bit)")
figure(shot("sch_FLAG_LOG"), "Schematic khối FLAG_LOG (logic cờ SEC/DED/ERR)")
h3("2.3.4. Khối chọn chế độ MODE_MUX và các cấu hình so sánh")
para("Mỗi bit ra dùng hai MUX2 nối tầng: tầng 1 do M0 chọn giữa D và RX[12:5], tầng 2 do M1 chọn giữa kết quả đó và ngõ ra Decoder. MUX2 kiểu cổng truyền có đệm hai tầng đảo để phục hồi biên độ và lái tải. Ba cờ được AND với M1. Tổng %d transistor." % TC["MODE_MUX"])
figure(shot("sch_MODE_MUX"), "Schematic khối MODE_MUX")
figure(shot("viva_blk_MODE_MUX"), "Dạng sóng Spectre khối MODE_MUX trên ViVA")
table("Bốn cấu hình so sánh (Bảng A) và số transistor", ["Cấu hình", "Cấu trúc", "Số transistor"],
      [["Baseline", "8 BUF, không bảo vệ", TC["CFG_BASE"]], ["+Parity", "7 XOR mã hóa + 8 XOR kiểm tra + 8 BUF, chỉ phát hiện lỗi lẻ", TC["CFG_PARITY"]],
       ["+Hamming (12,8)", "4 cây XOR mã hóa + 4 cây syndrome + 8 AND4 + 8 XOR sửa (SEC)", TC["CFG_HAM12"]],
       ["+SEC-DED (13,8)", "HAM_ENC + HAM_DEC đầy đủ (SEC + DED)", TC["CFG_SECDED"]]], widths=[3.5, 9.5, 3])
for k, nm in [("CFG_BASE", "Baseline"), ("CFG_PARITY", "+Parity"), ("CFG_HAM12", "+Hamming(12,8)"), ("CFG_SECDED", "+SEC-DED(13,8)")]:
    figure(shot("sch_" + k), "Schematic cấu hình so sánh %s (%s)" % (k, nm), width=14)

# =========================================================================== CHƯƠNG 3
chapter("Môi trường kiểm chứng và kịch bản mô phỏng")
h2("3.1. Mô hình chuẩn (golden model) Python")
para("Mô hình chuẩn hamming_secded_13_8_golden_model.py của nhóm hiện thực hàm encode/decode/run_system theo đúng ma trận H. Trong quá trình hoàn thiện, nhóm phát hiện và sửa một lỗi thụt dòng làm tệp không chạy được (một dòng gọi run_system bị dời lên đầu tệp). Sau khi sửa, mô hình tự kiểm chứng vét cạn: 256/256 từ mã hợp lệ, 3.328/3.328 lỗi đơn được sửa và 19.968/19.968 lỗi kép được phát hiện.")
para("Một bộ kiểm chứng độc lập (verify.py) đối chiếu mô hình mức cổng của chính netlist transistor với golden model. Kết quả được tóm tắt trong Bảng 3.1.")
vl = [l for l in VL.splitlines() if l.startswith(("HAM_", "EDAC_TOP", "TableC", "RAW"))]
table("Kết quả kiểm chứng mô hình mạch so với golden model", ["Hạng mục kiểm chứng"], [[l] for l in vl], widths=[16], size=10)
h2("3.2. Testbench và vector kiểm tra trên Cadence")
para("Tất cả testbench được sinh tự động (tbgen.py) dưới dạng netlist Spectre và chạy bằng Spectre 12.1 với mô hình gpdk090.scs (section NN/FF/SS/FS/SF). Ngõ vào là nguồn PWL cạnh 50 ps; mỗi ngõ ra tải 10 fF; công suất lấy từ dòng nguồn VVDD. Ở testbench cell, mỗi ngõ vào được lái qua một BUF thực (cấp nguồn riêng VDRV để không tính vào công suất DUT), chuỗi kích thích đi qua mọi tổ hợp ngõ vào theo mã Gray tiến và lùi để mọi cung chuyển trạng thái đều xuất hiện.")
if os.path.exists(shot("tb_ade")):
    figure(shot("tb_ade"), "Thiết lập mô phỏng trên Cadence (Virtuoso/Spectre) trong máy ảo", width=15)
table("Danh sách testbench Spectre", ["Testbench", "Đối tượng", "Kích thích", "Đại lượng đo"],
      [["cell_<CELL>", "10 cell", "Gray code, T = 2 ns", "t_pLH, t_pHL, t_r, t_f, P_avg, P_leak, PDP"],
       ["chain/chainB_<XOR>", "6 tầng XOR", "xung 4 ns qua chân A hoặc B", "trễ tích luỹ, V_OH/V_OL từng tầng"],
       ["sys_vectors", "EDAC_TOP", "55 vector 8 kịch bản, T = 5 ns", "chức năng so golden, trễ, công suất"],
       ["sys_cp", "EDAC_TOP", "14 vector đường găng, T = 4 ns", "trễ đường găng, PVT"],
       ["sys_rand", "EDAC_TOP", "40 vector ngẫu nhiên mọi chế độ", "chức năng, công suất trung bình"],
       ["cfg_<CFG>", "4 cấu hình", "32 dữ liệu ngẫu nhiên, T = 4 ns", "trễ, P_avg, P_leak (Bảng A)"],
       ["blk_<BLOCK>", "4 khối con", "24 vector ngẫu nhiên", "trễ, công suất từng khối"],
       ["mc_cp", "EDAC_TOP", "Monte Carlo 50 lần (mismatch)", "μ, σ của trễ và công suất (Bảng E)"]], widths=[3.2, 2.8, 4.8, 5.2], size=10)
h2("3.3. Mô tả 8 kịch bản kiểm chứng chức năng")
table("Tám kịch bản kiểm chứng (55 vector, xuất từ golden model)", ["Kịch bản", "Chế độ", "Nội dung", "Số vector"],
      [["S1_BYPASS", "00", "Truyền thẳng, mặt nạ lỗi bị bỏ qua", 6], ["S2_CODEC", "10", "Mã hóa – giải mã không lỗi", 8],
       ["S3_SEC_DATA", "11", "Lỗi 1-bit trên d0..d7, kỳ vọng sửa + SEC", 8], ["S4_SEC_PARITY", "11", "Lỗi 1-bit trên bit chẵn lẻ", 5],
       ["S5_DED_2BIT", "11", "Lỗi 2-bit, kỳ vọng DED", 8], ["S6_ERR_3BIT", "11", "Lỗi 3-bit (sửa sai hoặc ngoài miền)", 6],
       ["S7_RAW_VS_PROT", "01/11", "Cùng lỗi, so RAW với PROTECTED", 8], ["S8_TRANSITIONS", "hỗn hợp", "Chuyển chế độ liên tiếp", 6]],
      widths=[3.6, 2, 8, 2.2], size=10)
h2("3.4. Phương pháp đo PPA, góc PVT và Monte Carlo")
para("Độ trễ được đo giữa điểm 50 %% VDD của ngõ vào gây chuyển trạng thái và điểm 50 %% VDD của ngõ ra; với khối nhiều ngõ ra, độ trễ một vector là thời điểm ngõ ra cuối cùng ổn định, và độ trễ đường găng là giá trị lớn nhất trên tập vector. Công suất trung bình P_avg = VDD·(1/T)∫I_VDD dt trên toàn bộ chuỗi vector; công suất tĩnh lấy trung bình dòng ở 300 ps cuối mỗi trạng thái (cell) hoặc phân tích DC (cấu hình). PDP = P_avg × t_p.")
para("Các góc PVT gồm: FF/−40 °C/1,32 V (nhanh nhất), TT ở −40/27/125 °C và 1,08/1,2/1,32 V, FS, SF và SS/125 °C/1,08 V (chậm nhất). Monte Carlo dùng khối thống kê stat_mis có sẵn trong gpdk090_mos.scs (biến thiên lệch phối hợp cục bộ của V_th, μ0 và kích thước), 50 lần chạy trên chuỗi vector gây ra độ trễ lớn nhất ở góc TT. Toàn bộ quy trình được chạy theo lô (batch) trong máy ảo CentOS có cài Cadence IC 6.1.5/MMSIM 12.1; netlist được nạp vào máy ảo qua ảnh ISO và kết quả PSF được lấy ra qua đĩa trao đổi để phân tích bằng Python.")

# =========================================================================== CHƯƠNG 4
chapter("Kết quả mô phỏng, đánh giá PPA và thảo luận")
h2("4.1. Đặc tính thư viện cell và so sánh ba kiểu XOR (Bảng B)")
rows = []
for k in ["INV", "BUF", "NAND2", "NAND3", "NOR2", "NOR3", "MUX2", "XOR_CMOS", "XOR_TG", "XOR_PT"]:
    r = c.get(k)
    if r: rows.append([k, r["T"], ps(r["tpLH"]), ps(r["tpHL"]), ps(r["tp"]), uw(r["Pavg"]), nw(r["Pleak"]), fj(r["PDP"]), "%.3f" % r["VOH"]])
table("Đặc tính cell ở TT, 1,2 V, 27 °C, CL = 10 fF, chu kỳ chuyển trạng thái 2 ns",
      ["Cell", "T", "t_pLH (ps)", "t_pHL (ps)", "t_p (ps)", "P_avg (µW)", "P_leak (nW)", "PDP (fJ)", "V_OH (V)"], rows,
      widths=[2.3, 1, 1.8, 1.8, 1.6, 1.9, 2, 1.7, 1.7], size=9.5)
for _c in ["INV", "BUF", "NAND2", "NAND3", "NOR2", "NOR3", "MUX2"]:
    figure(shot("viva_cell_" + _c), "Dạng sóng Spectre cell %s trên ViVA (Virtuoso Visualization & Analysis XL)" % _c, width=15)
x1, x2, x3 = c["XOR_CMOS"], c["XOR_TG"], c["XOR_PT"]
para("Ba kiểu XOR được so sánh trong Bảng B (%s) và %s. XOR transistor thông chỉ cần %d transistor (ít hơn 50 %% so với CMOS tĩnh) và có công suất thấp nhất (%s µW), nhưng V_OH chỉ đạt %.3f V do nMOS không truyền trọn mức 1 và t_pLH lớn (%s ps). XOR cổng truyền đạt cân bằng tốt nhất: %d transistor, t_p = %s ps, PDP = %s fJ. XOR CMOS tĩnh có PDP lớn nhất (%s fJ) vì 12 transistor và hai bộ đảo nội, nhưng ngõ ra được phục hồi hoàn toàn."
     % (nexttab(), nextfig(), x3["T"], uw(x3["Pavg"]), x3["VOH"], ps(x3["tpLH"]), x2["T"], ps(x2["tp"]), fj(x2["PDP"]), fj(x1["PDP"])))
rB = []
for k in ["XOR_CMOS", "XOR_TG", "XOR_PT"]:
    r = c[k]; a = ch[k]["stage"]; b = chB[k]["stage"]
    rB.append([k, r["T"], ps(r["tp"]), uw(r["Pavg"]), fj(r["PDP"]), "%.2f / %.2f / %.2f" % (a[3]["VOH"], a[4]["VOH"], a[5]["VOH"]),
               "%.2f / %.2f / %.2f" % (b[3]["VOH"], b[4]["VOH"], b[5]["VOH"]), ps(a[5]["delay"]) if a[5]["VOH"] > .7 else "hỏng"])
table("Bảng B – So sánh ba kiểu XOR/XNOR (V_OH sau 4/5/6 tầng nối tầng)", ["XOR", "T", "t_p (ps)", "P_avg (µW)", "PDP (fJ)",
      "V_OH qua chân A (V)", "V_OH qua chân B (V)", "Trễ 6 tầng A (ps)"], rB, widths=[2.2, 0.9, 1.6, 1.8, 1.6, 3.2, 3.2, 2], size=9.5)
figure(FIG + "/xor_compare_bars.png", "So sánh số transistor, độ trễ, công suất và PDP của ba kiểu XOR")
figure(shot("viva_cell_XOR_CMOS"), "Dạng sóng XOR CMOS tĩnh (XOR_CMOS) trên ViVA")
figure(shot("viva_cell_XOR_TG"), "Dạng sóng XOR cổng truyền (XOR_TG) trên ViVA")
figure(shot("viva_cell_XOR_PT"), "Dạng sóng XOR transistor thông (XOR_PT) trên ViVA – mức cao bị suy giảm")
para("Khi nối tầng 6 XOR (%s, %s), khác biệt trở nên rõ rệt. Nếu tín hiệu đi qua chân A (đường truyền qua transistor), XOR cổng truyền không có tầng phục hồi nên độ trễ tích luỹ tăng nhanh ở các tầng đầu, còn XOR transistor thông giữ V_OH khoảng %.2f V sau 6 tầng. Nếu tín hiệu đi qua chân B (đưa vào cực cổng của tầng sau), mức cao suy giảm của XOR transistor thông làm tầng kế tiếp dẫn yếu dần: V_OH giảm %.2f → %.2f → %.2f V ở tầng 2–4 và tín hiệu mất hẳn từ tầng 5. Trong khi đó XOR CMOS tĩnh và cổng truyền giữ trọn 1,2 V ở mọi tầng. Điều này xác nhận Giả thuyết 3 và là lý do nhóm chọn XOR CMOS tĩnh cho mọi cây XOR có độ sâu 3–4 tầng trong Encoder/Decoder."
     % (nextfig(), nextfig(2), ch["XOR_PT"]["stage"][5]["VOH"], chB["XOR_PT"]["stage"][1]["VOH"], chB["XOR_PT"]["stage"][2]["VOH"], chB["XOR_PT"]["stage"][3]["VOH"]))
figure(FIG + "/sim_xor_chain_A.png", "Chuỗi 6 tầng XOR, tín hiệu qua chân A: V_OH và độ trễ tích luỹ")
figure(FIG + "/sim_xor_chain_B.png", "Chuỗi 6 tầng XOR, tín hiệu qua chân B: XOR transistor thông sụp mức sau 4 tầng")
figure(shot("viva_chainB_XOR_CMOS"), "ViVA: ngõ ra từng tầng chuỗi 6 XOR CMOS tĩnh (qua chân B) – giữ đủ 1,2 V")
figure(shot("viva_chainB_XOR_TG"), "ViVA: ngõ ra từng tầng chuỗi 6 XOR cổng truyền (qua chân B) – giữ đủ 1,2 V")
figure(shot("viva_chainB_XOR_PT"), "ViVA: ngõ ra từng tầng chuỗi 6 XOR transistor thông (qua chân B) – mức cao sụp từ 1,2 V xuống mV")

h2("4.2. Kiểm chứng chức năng và độ bao phủ lỗi (Bảng C)")
h3("4.2.1. Dạng sóng 8 kịch bản và đối chiếu golden model")
if top:
    para("Mô phỏng Spectre mức transistor của EDAC_TOP với 55 vector của 8 kịch bản cho kết quả khớp %d/%d vector với golden model (so sánh Y[7:0] và ba cờ tại cuối mỗi chu kỳ 5 ns). Chuỗi 40 vector ngẫu nhiên trên cả bốn chế độ cũng khớp %d/%d. %s minh họa dạng sóng của chuỗi vector đường găng."
         % (top["npass"], top["n"], rnd.get("npass", 0), rnd.get("n", 0), nextfig()))
figure(FIG + "/sim_EDAC_TOP_critical_path.png", "Dạng sóng EDAC_TOP (Spectre, TT) – dữ liệu, mặt nạ lỗi, ngõ ra và cờ")
figure(shot("viva_sys_EDAC_TOP_vectors"), "ViVA: dạng sóng 8 kịch bản kiểm chứng (55 vector) trên EDAC_TOP")
figure(shot("viva_sys_EDAC_TOP_random"), "ViVA: dạng sóng EDAC_TOP với 40 vector ngẫu nhiên")
for _c, _n in [("CFG_BASE", "Baseline"), ("CFG_PARITY", "+Parity"), ("CFG_HAM12", "+Hamming(12,8)"), ("CFG_SECDED", "+SEC-DED(13,8)")]:
    figure(shot("viva_cfg_" + _c), "ViVA: dạng sóng cấu hình %s (%s), 32 vector" % (_c, _n))
if top:
    rows = []
    sc = ["S1_BYPASS"] * 6 + ["S2_CODEC"] * 8 + ["S3_SEC_DATA"] * 8 + ["S4_SEC_PARITY"] * 5 + ["S5_DED_2BIT"] * 8 + ["S6_ERR_3BIT"] * 6 + ["S7_RAW_VS_PROT"] * 8 + ["S8_TRANSITIONS"] * 6
    for r_ in top["rows"]:
        rows.append([r_["k"] + 1, sc[r_["k"]] if r_["k"] < len(sc) else "", "{:02b}".format(r_["mode"]), "0x%02X" % r_["data"], "{:013b}".format(r_["err"]),
                     "0x%02X" % r_["y"], "".join(map(str, r_["flags"])), "0x%02X" % r_["exp"], "".join(map(str, r_["exp_flags"])), "Đạt" if r_["pass"] else "SAI"])
    table("Kết quả Spectre so với golden model cho 55 vector (cờ theo thứ tự SEC DED ERR)",
          ["#", "Kịch bản", "M", "D", "ERR[12:0]", "Y (Spectre)", "Cờ", "Y (golden)", "Cờ", "KQ"], rows,
          widths=[0.8, 3.0, 0.8, 1.3, 3.0, 1.6, 1.0, 1.6, 1.0, 1.0], size=8)
h3("4.2.2. Thống kê độ bao phủ lỗi 1/2/3-bit")
table("Bảng C – Độ bao phủ lỗi trên toàn bộ 256 mẫu dữ liệu (chế độ PROTECTED)", ["Loại lỗi", "Số trường hợp", "Kết quả", "Tỉ lệ"],
      [["1-bit (SEC)", "3.328", "3.328 sửa đúng, SEC = 1", "100 %"], ["2-bit (DED)", "19.968", "19.968 phát hiện, DED = 1, SEC = 0", "100 %"],
       ["3-bit – sửa sai (miscorrection)", "73.216", "56.320 bị sửa sai dữ liệu (S ∈ 1..12)", "76,92 %"],
       ["3-bit – phát hiện ngoài miền", "73.216", "16.896 báo DED (S ∈ 13..15)", "23,08 %"], ["3-bit – bỏ sót hoàn toàn", "73.216", "0", "0 %"],
       ["RAW vs PROTECTED, lỗi 1-bit dữ liệu", "2.048", "RAW đúng 0 – PROTECTED đúng 2.048", "0 % / 100 %"]], widths=[5, 2.4, 6.4, 2.2], size=10)
para("Thống kê vét cạn được tính trên mô hình mức cổng của chính netlist transistor (đã chứng minh tương đương với golden model) vì mô phỏng analog 96.512 trường hợp là không khả thi; các trường hợp đại diện của từng loại (S3–S7) đã được xác nhận bằng Spectre ở mục 4.2.1. Kết quả cho thấy mã SEC-DED bảo vệ trọn vẹn lỗi 1 và 2 bit, nhưng với lỗi 3 bit có tới 76,92 % trường hợp bị sửa sai do syndrome trùng với một vị trí hợp lệ – đây là giới hạn cố hữu của mã có d_min = 4.")

h2("4.3. Đánh giá chi phí PPA giữa các cấu hình bảo vệ (Bảng A)")
h3("4.3.1. So sánh diện tích, độ trễ, công suất và PDP")
base = cfgR.get("CFG_BASE")
rows = []
for k, nm in [("CFG_BASE", "Baseline"), ("CFG_PARITY", "+Parity"), ("CFG_HAM12", "+Hamming(12,8)"), ("CFG_SECDED", "+SEC-DED(13,8)")]:
    r = cfgR.get(k)
    if not r: continue
    rows.append([nm, r["T"], "%.1f×" % (r["T"] / base["T"]), ps(r["dmax"]), uw(r["Pavg"]), nw(r["Pleak"]) if r["Pleak"] else "–",
                 fj(r["Pavg"] * r["dmax"]), "%d/%d" % (r["func_ok"], r["n"])])
if rows:
    table("Bảng A – Chi phí bảo vệ của bốn cấu hình (TT, 32 dữ liệu ngẫu nhiên, T = 4 ns)",
          ["Cấu hình", "Số T", "So Baseline", "Trễ max (ps)", "P_avg (µW)", "P_tĩnh (nW)", "PDP (fJ)", "Y = D"], rows,
          widths=[3.2, 1.3, 1.8, 1.9, 1.8, 1.9, 1.8, 1.4], size=9.5)
    s_ = cfgR["CFG_SECDED"]
    para("So với Baseline, cấu hình SEC-DED tăng số transistor %.1f lần, độ trễ từ %s ps lên %s ps và công suất từ %s µW lên %s µW. Phần lớn chi phí đến từ cây XOR của Encoder và SYN_GEN. Chuyển từ Hamming(12,8) lên SEC-DED(13,8) chỉ tốn thêm %d transistor (%.0f %%) nhưng có thêm khả năng phát hiện lỗi kép – tỉ lệ chi phí/lợi ích rất tốt. Giả thuyết 1 được xác nhận."
         % (s_["T"] / base["T"], ps(base["dmax"]), ps(s_["dmax"]), uw(base["Pavg"]), uw(s_["Pavg"]), s_["T"] - cfgR["CFG_HAM12"]["T"],
            100.0 * (s_["T"] - cfgR["CFG_HAM12"]["T"]) / cfgR["CFG_HAM12"]["T"]))
if os.path.exists(FIG + "/tableA_bars.png"):
    figure(FIG + "/tableA_bars.png", "Chi phí diện tích, độ trễ và công suất của bốn cấu hình")
if blkR:
    rows = [[b, r["T"], ps(r["dmax"]), uw(r["Pavg"])] for b, r in blkR.items() if r]
    table("Độ trễ và công suất từng khối con (24 vector ngẫu nhiên, T = 4 ns)", ["Khối", "Số T", "Trễ max (ps)", "P_avg (µW)"], rows, widths=[4, 2, 3, 3])
h3("4.3.2. Phân tích đường găng của hệ thống")
para("Độ trễ đường găng toàn hệ thống ở góc TT là %s ps (trung bình %s ps trên 14 vector), xảy ra khi dữ liệu thay đổi 0x00 → 0x0F đồng thời mặt nạ lỗi chuyển từ d0 sang d7. Đường găng đi qua: XOR mã hóa p_ov (3 tầng) → XOR bơm lỗi (1 tầng) → cây s_ov 13 ngõ vào (4 tầng) → NAND2–NOR2 của bộ định vị → XOR sửa bit → hai MUX2 có đệm. Như vậy phần Decoder (syndrome → định vị → sửa) chiếm phần lớn đường găng, phù hợp Giả thuyết 2; Encoder và Error Injection chỉ đóng góp 4 tầng XOR. Dạng sóng cũng cho thấy các xung nhiễu (glitch) ngắn trên Y và cờ do các đường có độ sâu khác nhau – đây là hiện tượng bình thường của logic tổ hợp và cần được chốt bởi thanh ghi khi tích hợp vào hệ thống đồng bộ."
     % (ps(cp["dmax"]), ps(cp["dmean"])))

h2("4.4. Độ ổn định theo góc PVT và Monte Carlo (Bảng D, Bảng E)")
order = [("FF_-40_1.32", "FF / −40 °C / 1,32 V"), ("NN_-40_1.2", "TT / −40 °C / 1,2 V"), ("NN_27_1.32", "TT / 27 °C / 1,32 V"), (None, "TT / 27 °C / 1,2 V"),
         ("FS_27_1.2", "FS / 27 °C / 1,2 V"), ("SF_27_1.2", "SF / 27 °C / 1,2 V"), ("NN_27_1.08", "TT / 27 °C / 1,08 V"),
         ("NN_125_1.2", "TT / 125 °C / 1,2 V"), ("SS_125_1.08", "SS / 125 °C / 1,08 V")]
rows = []
for k, nm in order:
    r = cp if k is None else pv.get("sys_cp_" + k)
    if r: rows.append([nm, ps(r["dmax"]), "%.2f" % (r["dmax"] / cp["dmax"]), uw(r["Pavg"]), "%d/%d" % (r["npass"], r["n"])])
table("Bảng D – Độ trễ đường găng và công suất EDAC_TOP theo góc PVT (mức schematic)", ["Góc PVT", "Trễ găng (ps)", "Chuẩn hóa", "P_avg (µW)", "Chức năng"], rows,
      widths=[5.5, 2.6, 2.2, 2.6, 2.4])
ss = pv["sys_cp_SS_125_1.08"]; ff = pv["sys_cp_FF_-40_1.32"]
para("Độ trễ thay đổi từ %s ps (FF/−40 °C/1,32 V) đến %s ps (SS/125 °C/1,08 V), tức gấp %.1f lần giữa hai góc cực trị và %.2f lần so với TT; hệ thống vẫn đúng chức năng %d/%d vector ở mọi góc. Nhiệt độ cao và điện áp thấp là hai yếu tố làm chậm mạnh nhất (độ linh động giảm, dòng bão hòa giảm). Với chu kỳ 4 ns dùng trong mô phỏng, biên thời gian ở góc xấu nhất còn hơn 2 ns – Giả thuyết 4 được xác nhận."
     % (ps(ff["dmax"]), ps(ss["dmax"]), ss["dmax"] / ff["dmax"], ss["dmax"] / cp["dmax"], min(v["npass"] for v in RES["pvt"].values()), ss["n"]))
figure(FIG + "/pvt_corners.png", "Độ trễ đường găng và công suất theo góc PVT")
if mcR:
    table("Bảng E – Thống kê Monte Carlo (50 lần, biến thiên mismatch của gpdk090, TT 27 °C 1,2 V)", ["Đại lượng", "μ", "σ", "Min", "Max", "σ/μ"],
          [["Trễ đường găng (ps)", ps(mcR["d_mu"]), "%.2f" % (mcR["d_sd"] * 1e12), ps(mcR["d_min"]), ps(mcR["d_max"]), "%.2f %%" % (100 * mcR["d_sd"] / mcR["d_mu"])],
           ["Công suất TB (µW)", uw(mcR["P_mu"]), "%.3f" % (mcR["P_sd"] * 1e6), "–", "–", "%.2f %%" % (100 * mcR["P_sd"] / mcR["P_mu"])]],
          widths=[4, 2.2, 2, 2, 2, 2])
    para("Phân bố độ trễ có μ = %s ps và σ = %.2f ps; biên thiết kế μ + 3σ = %s ps. Tất cả %d/%d lần chạy cho kết quả chức năng đúng. Biến thiên do lệch phối hợp cục bộ nhỏ hơn nhiều so với biến thiên do góc công nghệ và nhiệt độ ở Bảng D, nên biên thời gian nên được đặt theo góc SS/125 °C."
         % (ps(mcR["d_mu"]), mcR["d_sd"] * 1e12, ps(mcR["d_mu"] + 3 * mcR["d_sd"]), mcR["nok"], mcR["n"]))
    if os.path.exists(FIG + "/mc_hist.png"):
        figure(FIG + "/mc_hist.png", "Phân bố độ trễ đường găng và công suất qua 50 lần Monte Carlo")

h2("4.5. So sánh với các công trình tham khảo")
s_ = cfgR.get("CFG_SECDED") or {}
para("Bài báo P2 [4] tổng hợp ASIC nhiều mã SEC-DED; mã (14,8) có diện tích 1150,95, công suất 138,02 và độ trễ 292,7 theo đơn vị của bài báo (thư viện chuẩn, công cụ tổng hợp). Mạch (13,8) của nhóm được thiết kế full-custom với cấu trúc tương đương, độ trễ encoder+decoder đo được %s ps cùng bậc với 292,7 của P2 (chênh lệch do nhóm dùng XOR CMOS tĩnh 12T, tải 10 fF và bao gồm cả logic cờ). Noorbasha và cộng sự [7] báo cáo bộ mã Hamming CMOS ở 90 nm với số transistor cùng bậc vài trăm; nhóm cần %d transistor cho Encoder và %d cho Decoder. Kết quả nằm trong cùng bậc độ lớn với tài liệu tham khảo, đúng như kỳ vọng trong đề cương."
     % (ps(s_.get("dmax")), TC["HAM_ENC"], TC["HAM_DEC"]))
if os.path.exists(shot("layout_INV")) or os.path.exists(shot("layout_XOR_CMOS")):
    h2("4.6. Layout và kiểm tra DRC/LVS")
    for nm in ["INV", "XOR_CMOS"]:
        if os.path.exists(shot("layout_" + nm)):
            figure(shot("layout_" + nm), "Layout %s trên Virtuoso Layout XL (gpdk090)" % nm, width=13)
        if os.path.exists(shot("drc_" + nm)):
            figure(shot("drc_" + nm), "Kết quả DRC của %s" % nm, width=13)
        if os.path.exists(shot("lvs_" + nm)):
            figure(shot("lvs_" + nm), "Kết quả LVS của %s" % nm, width=13)

# =========================================================================== CHƯƠNG 5
chapter("Kết luận và hướng phát triển")
h2("5.1. Kết quả đạt được và kiểm chứng giả thuyết")
para("Đề tài đã thiết kế hoàn chỉnh ở mức transistor hệ thống EDAC Hamming SEC-DED (13,8) gồm %d transistor trên công nghệ gpdk090 bằng Cadence Virtuoso, với thư viện 10 cell, 9 khối con và 4 cấu hình so sánh. Các kết quả chính:" % TC["EDAC_TOP"])
bullet("Chức năng: Spectre khớp golden model %d/%d vector của 8 kịch bản và %d/%d vector ngẫu nhiên; sửa 100 %% lỗi 1-bit, phát hiện 100 %% lỗi 2-bit, 0 %% bỏ sót lỗi 3-bit (76,92 %% sửa sai, 23,08 %% phát hiện)." % (top.get("npass", 0), top.get("n", 0), rnd.get("npass", 0), rnd.get("n", 0)))
bullet("Hiệu năng: trễ đường găng %s ps (TT), %s ps (SS/125 °C/1,08 V), %s ps (FF/−40 °C/1,32 V)." % (ps(cp["dmax"]), ps(ss["dmax"]), ps(ff["dmax"])))
bullet("Công suất: %s µW trung bình cho toàn hệ thống ở chu kỳ 4 ns (TT)." % uw(cp["Pavg"]))
bullet("Bảng B: XOR transistor thông ít transistor nhất nhưng mất mức logic khi nối tầng; XOR cổng truyền có PDP tốt nhất; XOR CMOS tĩnh bền vững nhất và được chọn cho hệ thống.")
para("Bốn giả thuyết trong đề cương đều được xác nhận: (1) SEC-DED làm tăng đáng kể diện tích và công suất so với Baseline; (2) đường găng nằm ở chuỗi syndrome → định vị → sửa của Decoder; (3) XOR transistor thông suy giảm điện áp khi nối tầng còn XOR cổng truyền giữ biên độ; (4) góc PVT xấu làm tăng mạnh độ trễ, trong khi Monte Carlo mismatch chỉ gây phân tán nhỏ.")
h2("5.2. Hạn chế của đề tài")
bullet("Mã SEC-DED sửa sai 76,92 % lỗi 3-bit; cần mã mạnh hơn (DEC-TED, BCH) hoặc bổ sung CRC nếu môi trường có lỗi chùm.")
bullet("Các đánh giá chính ở mức schematic, chưa xét điện dung/điện trở ký sinh sau layout; số transistor chỉ là đại diện tương đối cho diện tích.")
bullet("Mạch là tổ hợp thuần túy nên xuất hiện glitch trên ngõ ra trong thời gian chuyển; chưa có thanh ghi đồng bộ ở ngõ vào/ra.")
bullet("Monte Carlo của gpdk090 chỉ mô hình hóa biến thiên mismatch cục bộ, chưa có biến thiên quá trình toàn cục.")
h2("5.3. Hướng phát triển")
bullet("Hoàn thiện layout toàn chip, trích ký sinh và mô phỏng hậu layout; tối ưu kích thước transistor trên đường găng.")
bullet("Dùng XOR cổng truyền hoặc XOR 10T/GDI cho các nhánh không găng để giảm diện tích và công suất.")
bullet("Tích hợp với bộ nhớ SRAM (ECC-RAM), thêm thanh ghi pipeline và mở rộng độ rộng bus lên 16/32/64 bit (mã Hsiao (22,16), (39,32), (72,64)).")

# =========================================================================== REFERENCES
doc.add_page_break()
h = doc.add_heading("TÀI LIỆU THAM KHẢO", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
refs = ["N. H. E. Weste and D. M. Harris, CMOS VLSI Design: A Circuits and Systems Perspective, 4th ed. Boston, MA, USA: Pearson/Addison-Wesley, 2011.",
        "J. M. Rabaey, A. Chandrakasan, and B. Nikolić, Digital Integrated Circuits: A Design Perspective, 2nd ed. Upper Saddle River, NJ, USA: Prentice Hall, 2003.",
        "S. Lin and D. J. Costello, Error Control Coding, 2nd ed. Upper Saddle River, NJ, USA: Pearson, 2004.",
        "\"Design of SEC-DED and SEC-DED-DAEC codes of different lengths,\" arXiv:2002.07507, 2020.",
        "R. W. Hamming, \"Error detecting and error correcting codes,\" Bell Syst. Tech. J., vol. 29, no. 2, pp. 147–160, 1950.",
        "M. Y. Hsiao, \"A class of optimal minimum odd-weight-column SEC-DED codes,\" IBM J. Res. Develop., vol. 14, no. 4, pp. 395–401, 1970.",
        "F. Noorbasha et al., \"VLSI implementation of encryption and decryption system using Hamming code algorithm,\" Int. J. Eng. Res. Appl. (IJERA), 2014.",
        "S.-M. Kang and Y. Leblebici, CMOS Digital Integrated Circuits: Analysis and Design, 3rd ed. New York, NY, USA: McGraw-Hill, 2003.",
        "J.-M. Wang, S.-C. Fang, and W.-S. Feng, \"New efficient designs for XOR and XNOR functions on the transistor level,\" IEEE J. Solid-State Circuits, vol. 29, no. 7, pp. 780–786, 1994.",
        "M. Tang, \"Comparison of CMOS XOR and XNOR gate design,\" M.S. thesis, Oregon Health & Science Univ., 2002.",
        "R. Rai et al., \"VLSI implementation of Hamming code for molecular communication,\" Springer, 2021.",
        "Cadence Design Systems, Generic Process Design Kit gpdk090 v4.6 – Spectre model files and design rules, 2013."]
for i, r_ in enumerate(refs, 1):
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(1.0); p.paragraph_format.first_line_indent = Cm(-1.0)
    p.add_run("[%d] " % i + r_)

# =========================================================================== APPENDIX
doc.add_page_break()
h = doc.add_heading("PHỤ LỤC", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
h2("Phụ lục A. Cấu trúc thư mục kết quả")
for l in ["01_BaoCao/ – báo cáo .docx và .pdf", "02_Hinh_Cadence/ – ảnh chụp schematic, symbol, môi trường Virtuoso (tên tệp theo tên mạch)",
          "03_Hinh_MoPhong/ – dạng sóng và biểu đồ vẽ từ kết quả Spectre", "04_Netlist_Spectre/ – toàn bộ testbench .scs",
          "05_KetQua_MoPhong/ – results.json, bảng CSV, log Spectre", "06_Scripts/ – design.py, tbgen.py, skillgen.py, analyze.py, verify.py",
          "07_Virtuoso_SKILL/ – gen_edac.il tạo thư viện EDAC_HAMMING"]:
    bullet(l)
h2("Phụ lục B. Trích netlist Spectre của cell XOR_CMOS")
for l in Dz.spectre_subckts("XOR_CMOS").splitlines():
    p = doc.add_paragraph(); r = p.add_run(l); r.font.name = "Courier New"; r.font.size = Pt(9); p.paragraph_format.space_after = Pt(0)
