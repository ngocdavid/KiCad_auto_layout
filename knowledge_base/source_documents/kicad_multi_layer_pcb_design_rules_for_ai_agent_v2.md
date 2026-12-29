# KiCad Multi-Layer PCB Design Rules for AI Agent — Version 2.0 (2L / 4L / 6L / 8L)

**Mục tiêu:** Bộ quy tắc kỹ thuật chuẩn hóa có tính cưỡng chế cao giúp AI Agent thực thi thiết kế mạch điện tử trên KiCad 8/9 đạt chuẩn công nghiệp về Toàn vẹn Tín hiệu (SI), Toàn vẹn Nguồn (PI), Tương thích Điện từ (EMC) và Khả năng Gia công (DFM/DFT) — từ mạch MCU 2/4 lớp đến hệ thống SoC/FPGA 6/8 lớp tích hợp SMPS, RF, RAM DDR và Camera MIPI CSI-2.

**Mức độ cưỡng chế (Enforcement Levels):**
*   `[CRITICAL]`: Bắt buộc tuân thủ tuyệt đối. Vi phạm sẽ chặn bước chuyển giai đoạn hoặc chặn xuất hồ sơ sản xuất.
*   `[HIGH]`: Quy tắc chuẩn công nghiệp; chỉ được ngoại lệ khi có ghi chú kỹ thuật rõ ràng trong báo cáo audit.
*   `[STANDARD]`: Thực hành tối ưu cần áp dụng mặc định khi không gian mạch cho phép.

**Ngưỡng kích hoạt chế độ High-Speed (Áp dụng xuyên suốt cả 3 nhóm):**
*   Đánh giá đường mạch theo thời gian sườn xung nhanh nhất $t_r$ của linh kiện, không dựa vào tần số xung nhịp cơ bản:
    $$f_{\max}\text{ (GHz)} \approx \frac{0.5}{t_r\text{ (ns)}}$$
*   Bắt buộc áp dụng quy tắc đường truyền kiểm soát trở kháng khi chiều dài vật lý đường mạch vượt quá chiều dài tới hạn:
    $$L_{\text{crit}} = \frac{\lambda_{\text{dielectric}}}{12} = \frac{c}{12 \cdot f_{\max} \cdot \sqrt{\varepsilon_r}}$$

---

## 1. SCH — Schematic & Pre-Layout Rules

Mọi ràng buộc về Net, nguồn, chống nhiễu, hoán đổi chân và khả năng đo kiểm phải được khóa ngay từ sơ đồ nguyên lý (`.kicad_sch`) trước khi cập nhật sang PCB.

### `SCH-01` `[CRITICAL]` Đặt tên Net ngữ nghĩa & Phân loại Net Classes
*   Gắn Net Label ngữ nghĩa rõ ràng ngay trên Schematic kèm Directive Label / Net Class Rule để ánh xạ tự động vào PCB:
    *   **Nguồn:** `VIN`, `VBAT`, `PWR_5V`, `PWR_3V3`, `PWR_1V8`, `VDD_CORE` $\to$ `POWER_RAIL`.
    *   **Mạch chuyển mạch SMPS:** `SMPS_SW_*`, `SMPS_BOOT_*` $\to$ `SMPS_SW`; đường hồi tiếp `SMPS_FB_*`, `VOUT_SENSE_*` $\to$ `SMPS_FB`.
    *   **RF & Single-Ended $50\,\Omega$:** `RF_ANT`, `RF_50R_*`, `CLK_*` $\to$ `IMP_50_SE` (hoặc `RF_50R`).
    *   **Cặp vi sai tốc độ cao:** dùng hậu tố `_P`/`_N` hoặc `+`/`-` đồng nhất (`USB_D+`/`USB_D-` $\to$ `DIFF_90_USB`; `ETH_*`, `HDMI_*`, `PCIE_*` $\to$ `DIFF_100_HS`).
    *   **Analog trở kháng cao:** `ANA_ADC_*`, `ANA_SENS_*` $\to$ `ANALOG_HI_Z`.
    *   **RAM DDR:** `DDR_CLK`, `DDR_CMD`, `DDR_DQS`, `DDR_DQ_B0`..`DDR_DQ_B3`, `DDR_VREF`, `DDR_VDDQ`, `DDR_VTT`.
    *   **Camera MIPI CSI-2:** `CSI_CLK_P/N`, `CSI_D0..D3_P/N` $\to$ `MIPI_CSI`.
*   Quy ước màu hiển thị Net Class trên KiCad (bật chế độ hiển thị màu `All` trước khi layout): `RF`/`IMP_50_SE` (Vàng), `SMPS` (Hồng), `POWER_RAIL` (Đỏ), `GND` (Xám), `DIFF_90_USB`/`DIFF_100_HS` (Xanh lá), `DDR_*` (Cam/Tím theo Byte Lane), `MIPI_CSI` (Xanh ngọc), `SWD/DEBUG` (Xanh dương).

### `SCH-02` `[CRITICAL]` Kiến trúc Mass thống nhất (Cấm chia đôi AGND/DGND)
*   Sử dụng **duy nhất một Net `GND` thống nhất** cho toàn mạch (kể cả mạch Mixed-Signal, Audio, RF, SMPS và SoC tốc độ cao).
*   **Cấm** tách `AGND` và `DGND` rồi nối qua điện trở $0\,\Omega$ hoặc cuộn chặn ferrite trên nguyên lý vì sẽ tạo khe cắt mặt phẳng tham chiếu ở bước layout. Mọi cách ly nhiễu giữa khối số, nguồn xung và khối tương tự phải giải quyết bằng phân vùng không gian vật lý (`PLC-04`).

### `SCH-03` `[CRITICAL]` Phân bổ tụ lọc nguồn (Decoupling & Bulk)
*   Mỗi cặp chân nguồn `VDD`/`GND` của MCU, FPGA, SoC, DRAM, IC giao tiếp bắt buộc có tối thiểu một tụ gốm vỏ nhỏ (0402 hoặc 0201, điển hình $100\text{ nF}$) kèm ghi chú nhóm chân phục vụ.
*   Bổ sung tụ bulk ($4.7\text{--}10\,\mu\text{F}$) cho mỗi cụm nguồn chính và từng miền nguồn độc lập (`VDDA`, `VDDIO`, `VCORE`, `VDDQ`).

### `SCH-04` `[HIGH]` Cấu trúc chân hồi tiếp trên Connector & Header mở rộng
*   Mọi header, đầu nối cáp hoặc socket cắm module (RF, MCU, FPGA, camera, bus tốc độ cao) bắt buộc bố trí **nhiều chân `GND` xen kẽ** dọc theo hàng chân tín hiệu (tỷ lệ mục tiêu $1:1$ cho tín hiệu tốc độ cao).
*   **Cấm** dồn toàn bộ tín hiệu tốc độ cao vào một đầu connector và chỉ để một chân `GND` duy nhất ở góc xa.
*   Nếu buộc phải dùng module thương mại ít chân `GND`, đặt tụ $100\text{ nF}$ giữa chân `VCC` và `GND` ngay sát connector trên mạch chủ để mượn đường `VCC` làm đường hồi tiếp AC tần số cao.

### `SCH-05` `[HIGH]` Thiết kế cho Kiểm thử & Dự phòng (DFT & DNP)
*   Bố trí `Test Point` cho toàn bộ đường nguồn chính, chân `GND` tham chiếu sát điểm đo, `RESET`, xung nhịp và các bus gỡ lỗi/giao tiếp (`SWD`, `JTAG`, `UART`, `SPI`, `I2C`).
*   Đặt sẵn điện trở nối tiếp (series damping $22\text{--}33\,\Omega$) tại đầu phát của các đường clock hoặc bus tốc độ cao có sườn xung sắc.
*   Dự phòng footprint cấu hình `DNP` (Do Not Populate) cho điện trở kéo lên/xuống, bộ lọc RC/LC hoặc mạch phối hợp trở kháng Pi-network tại các nút nhạy cảm.

### `SCH-06` `[CRITICAL]` Quy tắc Nguyên lý cho RAM DDR (DDR3/3L, DDR4, LPDDR4)
*   **Quy tắc hoán đổi chân (Pin Swapping):**
    *   *Cho phép:* Hoán đổi tự do các bit `DQ` **nội bộ trong cùng 1 Byte Lane** (ví dụ `DQ0`--`DQ7` đổi cho nhau; `DQ8`--`DQ15` đổi cho nhau) để gỡ chéo dây tối đa trước khi layout; có thể hoán đổi nguyên cụm Byte Lane (ví dụ `Byte 0` $\leftrightarrow$ `Byte 1`) nếu bộ điều khiển DDR của SoC hỗ trợ.
    *   *Cấm tuyệt đối:* Không hoán đổi `DQS_P/N`, `DM/DBI`, `ADDR/CMD`, và cấm đổi lẻ bit `DQ` chéo giữa hai Byte Lane khác nhau.
*   **Hiệu chuẩn, điện áp chuẩn & đầu cuối:**
    *   Chân `ZQ` nối điện trở $240\,\Omega \pm 1\%$ xuống `GND` đặt sát chip.
    *   Đường `VREF_CA` / `VREF_DQ` dùng cặp trở chia áp $1\%$ kèm tụ lọc $100\text{ nF}$ đặt sát chân IC.
    *   Với **DDR3/DDR4 đa chip (Fly-by)**, bố trí cụm điện trở đầu cuối `VTT` ($39\text{--}49.9\,\Omega \pm 1\%$) nối vào đảo nguồn `VTT` ở cuối tuyến, kèm 1 tụ $100\text{ nF}$ xuống `GND` cho mỗi $2\text{--}4$ điện trở (LPDDR4 sử dụng ODT tích hợp, thường không cần `VTT` ngoài).
*   **Trễ nội bộ chân chip (Package Delay):** Nếu datasheet hoặc file IBIS của SoC/DRAM cung cấp bảng độ dài dây nội bộ từ khuôn chip ra bi BGA (Pin/Package Flight Time), trích xuất sẵn để nhập vào trường `Die length` của Pad trên KiCad 8/9 trước khi cân chiều dài.

### `SCH-07` `[CRITICAL]` Quy tắc Nguyên lý cho Camera MIPI CSI-2 (D-PHY)
*   Gom cặp xung `CSI_CLK_P/N` và các cặp dữ liệu `CSI_D0..D3_P/N` vào cùng Net Class `MIPI_CSI`; tách riêng `CAM_MCLK` ($24\text{ MHz}$), `CAM_I2C_SDA/SCL` và `CAM_PWDN/RST` sang Net Class riêng.
*   **Mạch bảo vệ ESD không tạo Stub:** Bắt buộc chọn mảng diode TVS điện dung ký sinh siêu thấp ($C_j \le 0.3\text{--}0.5\text{ pF}$/đường) dạng đóng gói **flow-through** (như họ TPD4E05U06, ESD5344D, RClamp0524P) để cặp vi sai đi xuyên thẳng qua chân linh kiện mà không rẽ nhánh chữ T.
*   **Cô lập nguồn cảm biến ảnh:** Cấp nguồn `AVDD` ($2.8\text{ V}$), `DVDD` ($1.2\text{ V}$), `DOVDD` ($1.8\text{ V}$) từ các LDO độ ồn thấp; chèn hạt Ferrite Bead lọc cao tần nếu lấy nguồn đầu vào từ mạch SMPS số.

### `SCH-08` `[CRITICAL]` Hoàn thiện Footprint, BOM & Cổng kiểm định ERC
*   $100\%$ linh kiện phải gắn đúng Footprint khớp bản vẽ cơ khí datasheet, có mã nhà sản xuất (`MPN`) hợp lệ và gắn mô hình 3D STEP cho toàn bộ linh kiện cơ khí, đầu nối và IC chính.
*   Đánh dấu `Exclude from BOM` cho Fiducials, Mounting Holes, Test Pads đồng trần.
*   Chạy `Electrical Rules Checker (ERC)` đạt **0 Errors** trước khi đồng bộ sang PCB (`Update PCB from Schematic`).

---

## 2. PLACEMENT — Stackup, Board Setup & Placement Rules

AI Agent tuyệt đối không kéo dây trước khi khóa xong `Board Setup`, cấu trúc `Physical Stackup`, bảng trễ truyền dẫn và hoàn tất vị trí mọi khối chức năng.

### `PLC-01` `[CRITICAL]` Khóa Board Setup & Physical Stackup trước khi xếp linh kiện
*   Nhập chính xác bảng Build-Up thực tế từ nhà máy gia công vào `File - Board Setup - Physical Stackup`: số lớp, độ dày đồng, mã prepreg/core, độ dày từng lớp điện môi $H$, hằng số điện môi $\varepsilon_r$, hệ số tổn hao $\tan\delta$ và tổng độ dày mạch (mặc định $1.6\text{ mm}$).
*   Bật `Include stackup height in track length calculation` trong mục `Constraints`.
*   Cấu hình Solder Mask:
    *   `Solder mask expansion = 0 mm` (để nhà máy tự bù theo quy trình).
    *   `Solder mask minimum web` $\ge 0.10\text{--}0.127\text{ mm}$ ($4\text{--}5\text{ mil}$).
    *   Bật **Tented Vias** mặc định toàn mạch, trừ via được chỉ định làm Test Point.

### `PLC-02` `[CRITICAL]` Ma trận chọn Stackup đa lớp (2L / 4L / 6L / 8L)
**Ba nguyên tắc bất biến cho mọi số lớp:**
1.  Mọi lớp `Signal` và mọi lớp `Power` bắt buộc nằm kề sát ít nhất một mặt phẳng `GND` liền mạch qua lớp điện môi (prepreg) mỏng.
2.  Cấm đặt hai lớp `Signal` kề trực tiếp nhau khi không có mặt phẳng tham chiếu ngăn cách.
3.  Giữ đối xứng cơ khí và mật độ đồng qua tâm mạch để chống cong vênh khi hàn reflow.

| Số lớp | Cấu hình Stackup khuyến nghị | Ứng dụng & Quy tắc vận hành bắt buộc |
| :--- | :--- | :--- |
| **2 lớp** | `L1: SIG + PWR`<br>`L2: Solid GND` | Chỉ dùng cho mạch tốc độ thấp. Giữ `L2` liền mạch tối đa; mỗi điểm nối mass quan trọng dùng cụm $2\text{--}3$ via song song để hạ tự cảm xuống dưới $100\text{ pH}$; tăng mạnh khoảng cách ngang chống xuyên âm. |
| **4 lớp (MCU/Mixed)** | `L1: SIG + PWR`<br>`L2: Solid GND`<br>`L3: Solid GND`<br>`L4: SIG + PWR` | **Ưu tiên số 1 cho mạch 4 lớp.** Cả `L1` và `L4` cách GND chỉ $0.11\text{--}0.20\text{ mm}$; đổ nguồn chính trên vùng trống `L4` tạo tụ phẳng ghép chặt với `L3`. Tránh cấu hình cũ `SIG/GND/PWR/SIG` trên mạch dày $1.6\text{ mm}$ khi lớp `PWR` bị chia mảnh. |
| **4 lớp (RF siêu sạch)** | `L1: SIG` / `L2: Solid GND` / `L3: SIG` / `L4: Solid GND` | Che chắn tối đa cho mạch RF/Analog nhạy nhiễu; chuyển `L1` $\leftrightarrow$ `L3` dùng chung mặt phẳng tham chiếu `L2` nên không cần Transfer Via. |
| **6 lớp (JLCPCB chuẩn)** | `L1: SIG` / `L2: Solid GND` / `L3: SIG` / `L4: GND (hoặc PWR)` / `L5: Solid GND` / `L6: SIG + PWR` | Dùng Build-Up chuẩn **`JLC06161H-3313`** bên dưới. Ưu tiên giữ cả `L2`, `L4`, `L5` làm `GND` để tối đa SI/EMC; nếu dùng `L4` làm `PWR` thì cấm `L3` cắt qua khe chia nguồn. |
| **8 lớp (JLCPCB chuẩn)** | `L1: SIG` / `L2: Solid GND` / `L3: SIG` / `L4: Solid GND` / `L5: PWR` / `L6: SIG` / `L7: Solid GND` / `L8: SIG` | Dùng Build-Up chuẩn **`JLC08161H-3313`** bên dưới cho SoC, FPGA, DDR3/DDR4/LPDDR4 và Camera MIPI CSI-2. |

### `PLC-03` `[CRITICAL]` Bảng Physical Stackup tiêu chuẩn JLCPCB 6L & 8L (`3313`, $1.6\text{ mm}$)

**Đặc quyền gia công JLCPCB từ 6 lớp trở lên (áp dụng làm chuẩn DFM):**
*   Độ rộng dây / khe hở tối thiểu tiêu chuẩn: $0.09\text{ mm} / 0.09\text{ mm}$ ($3.5 / 3.5\text{ mil}$) không phụ phí (khuyến nghị sàn thiết kế $\ge 0.10\text{ mm}$ trừ cặp $100\,\Omega$ lớp trong).
*   Via tối thiểu tiêu chuẩn: $0.20\text{ mm}$ drill / $0.45\text{ mm}$ pad (khuyến nghị $0.25 / 0.55\text{ mm}$ cho via thường).
*   **Miễn phí Via-in-Pad (Epoxy Filled & Capped — POFV) + mạ ENIG**, cho phép quạt chân trực tiếp BGA pitch $0.4\text{--}0.65\text{ mm}$ mà không gây hút thiếc hàn.

#### A. Stackup 6 lớp — `JLC06161H-3313` (FR-4 TG155/170, $1\text{ oz}$ ngoài / $0.5\text{ oz}$ trong, tổng dày $\approx 1.58\text{--}1.60\text{ mm}$)

| Lớp KiCad | Lớp vật lý | Cấu tạo | Độ dày ($\text{mm}$) | $\varepsilon_r$ ($1\text{ GHz}$) | Vai trò bắt buộc |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `F.Mask` | Solder Mask | LPI Green | $0.025$ | $3.80$ | Phủ cản hàn lớp trên |
| **`F.Cu`** | **L1 (Outer)** | **Copper $1\text{ oz}$** | **$0.035$** | — | **SIG (High-Speed / RF / Linh kiện)** — tham chiếu `In1.Cu` |
| *Dielectric 1* | Prepreg 1 | `3313*1` | **$0.0994$** | $4.05$ | *Ghép chặt L1 $\leftrightarrow$ L2* |
| **`In1.Cu`** | **L2 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | **GND (Mặt phẳng liền mạch tuyệt đối)** |
| *Dielectric 2* | Core 1 | FR-4 Core | $0.550$ | $4.60$ | *Cách ly dày L2 $\leftrightarrow$ L3* |
| **`In2.Cu`** | **L3 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | **SIG (Stripline tốc độ cao)** — tham chiếu `In3.Cu` & `In1.Cu` |
| *Dielectric 3* | Prepreg 2 | `3313*1` | **$0.0994$** | $4.05$ | *Ghép chặt L3 $\leftrightarrow$ L4* |
| **`In3.Cu`** | **L4 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | **GND (ưu tiên SI) hoặc PWR liền mạch (ưu tiên PDN)** |
| *Dielectric 4* | Core 2 | FR-4 Core | $0.550$ | $4.60$ | *Cách ly dày L4 $\leftrightarrow$ L5* |
| **`In4.Cu`** | **L5 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | **GND (Mặt phẳng liền mạch tuyệt đối)** |
| *Dielectric 5* | Prepreg 3 | `3313*1` | **$0.0994$** | $4.05$ | *Ghép chặt L5 $\leftrightarrow$ L6* |
| **`B.Cu`** | **L6 (Outer)** | **Copper $1\text{ oz}$** | **$0.035$** | — | **SIG + PWR (Tín hiệu + tuyến nguồn rộng)** — tham chiếu `In4.Cu` |
| `B.Mask` | Solder Mask | LPI Green | $0.025$ | $3.80$ | Phủ cản hàn lớp dưới |

#### B. Stackup 8 lớp — `JLC08161H-3313` (FR-4 TG155/170, $1\text{ oz}$ ngoài / $0.5\text{ oz}$ trong, tổng dày $\approx 1.56\text{--}1.60\text{ mm}$)

| Lớp KiCad | Lớp vật lý | Cấu tạo | Độ dày ($\text{mm}$) | $\varepsilon_r$ ($1\text{ GHz}$) | Trễ truyền ($t_{pd}$) | Vai trò bắt buộc |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `F.Mask` | Solder Mask | LPI Green | $0.025$ | $3.80$ | — | Phủ cản hàn lớp trên |
| **`F.Cu`** | **L1 (Outer)** | **Copper $1\text{ oz}$** | **$0.035$** | — | **$5.87\text{ ps/mm}$** | **SIG (Linh kiện / MIPI 0-via / RF / DDR Byte 1,3)** |
| *Dielectric 1* | Prepreg 1 | `3313*1` | **$0.0994$** | $4.05$ | — | *Ghép chặt L1 $\leftrightarrow$ L2* |
| **`In1.Cu`** | **L2 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | — | **GND 1 (Mặt phẳng liền mạch)** |
| *Dielectric 2* | Core 1 | FR-4 Core | $0.300$ | $4.60$ | — | *Core cách ly L2 $\leftrightarrow$ L3* |
| **`In2.Cu`** | **L3 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | **$6.87\text{ ps/mm}$** | **SIG (Dual-GND Stripline sạch nhất: MIPI / DDR CLK / DDR Byte 0,2)** |
| *Dielectric 3* | Prepreg 2 | `3313*1` | **$0.0994$** | $4.05$ | — | *Ghép chặt L3 $\leftrightarrow$ L4* |
| **`In3.Cu`** | **L4 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | — | **GND 2 (Mặt phẳng liền mạch)** |
| *Dielectric 4* | Core 2 | FR-4 Core | $0.350$ | $4.60$ | — | *Core giữa L4 $\leftrightarrow$ L5* |
| **`In4.Cu`** | **L5 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | — | **PWR (`VDD_CORE`, `VDDQ`, `3V3`, `1V8`)** |
| *Dielectric 5* | Prepreg 3 | `3313*1` | **$0.0994$** | $4.05$ | — | *Ghép chặt L5 $\leftrightarrow$ L6* |
| **`In5.Cu`** | **L6 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | **$6.87\text{ ps/mm}$** | **SIG (DDR ADDR/CMD hoặc bus trung bình — tham chiếu chính vào `In4.Cu`!)** |
| *Dielectric 6* | Core 3 | FR-4 Core | $0.300$ | $4.60$ | — | *Core cách ly L6 $\leftrightarrow$ L7* |
| **`In6.Cu`** | **L7 (Inner)** | **Copper $0.5\text{ oz}$** | **$0.0152$** | — | — | **GND 3 (Mặt phẳng liền mạch)** |
| *Dielectric 7* | Prepreg 4 | `3313*1` | **$0.0994$** | $4.05$ | — | *Ghép chặt L7 $\leftrightarrow$ L8* |
| **`B.Cu`** | **L8 (Outer)** | **Copper $1\text{ oz}$** | **$0.035$** | — | **$5.87\text{ ps/mm}$** | **SIG (Tụ decoupling BGA / linh kiện mặt đáy / DDR Byte)** |
| `B.Mask` | Solder Mask | LPI Green | $0.025$ | $3.80$ | — | Phủ cản hàn lớp dưới |

> **Cảnh báo vật lý trên `JLC08161H-3313`:**
> 1.  **Bẫy tham chiếu `In5.Cu`:** Vì điện môi `In5.Cu` $\leftrightarrow$ `In4.Cu` ($0.0994\text{ mm}$) mỏng gấp $3$ lần lõi `In5.Cu` $\leftrightarrow$ `In6.Cu` ($0.300\text{ mm}$), trên $75\%$ dòng hồi tiếp của `In5.Cu` chạy trên lớp **`In4.Cu (PWR)`**. Nếu đi `DDR ADDR/CMD` trên `In5.Cu`, toàn bộ vùng `In4.Cu` bên trên phải là đảo nguồn `VDDQ` liền mạch không cắt rãnh, khâu AC xuống `In3.Cu`/`In6.Cu (GND)` bằng tụ $100\text{ nF}$ đặt sát điểm chuyển lớp. **Cấm đi MIPI CSI-2 trên `In5.Cu`.**
> 2.  **Bẫy tốc độ truyền (Microstrip vs. Stripline):** Microstrip ($5.87\text{ ps/mm}$) truyền nhanh hơn Stripline ($6.87\text{ ps/mm}$) khoảng $17\%$ ($\approx 1.0\text{ ps/mm}$). Cấm cân chiều dài theo milimét khi trộn lẫn hai kiểu lớp trong cùng một DDR Byte Lane hoặc bus MIPI CSI-2.

### `PLC-04` `[CRITICAL]` Hệ tọa độ, Đường viền, Neo cơ khí, Fiducials & Phân vùng
*   Đặt cả `Grid Origin` và `Drill/Place File Origin` tại góc dưới bên trái mạch `(0, 0)` (trục Y hướng lên).
*   Vẽ một đường viền khép kín duy nhất trên `Edge.Cuts`, bo góc (`Fillet Lines`, bán kính $2\text{--}4\text{ mm}$); mọi khe cắt vẽ trên `Edge.Cuts`.
*   Khóa (`Lock`) toàn bộ linh kiện cơ khí trước tiên: `Mounting Holes`, đầu nối ngoại vi, nút nhấn, màn hình và LED chỉ thị.
*   Đặt $3$ `Global Fiducials` (pad đồng $1.0\text{ mm}$, mở solder mask đường kính $2.0\text{ mm}$) tại $3$ góc xa nhau nhất (tạo tam giác bất đối xứng) cho mỗi mặt có linh kiện SMD.
*   Gom và xếp gọn từng khối chức năng trước khi đưa vào bo; phân vùng vật lý (Spatial Partitioning) tách rõ khối SMPS và Digital ồn khỏi khối Analog, thạch anh và RF trên mặt phẳng `GND` thống nhất; lặp lại `Move - Rotate - Repeat` để gỡ chéo ratsnest.

### `PLC-05` `[CRITICAL]` Quy tắc đặt tụ lọc nguồn (Decoupling Placement)
*   Đặt tụ gốm giá trị nhỏ / vỏ nhỏ (0402/0201 $100\text{ nF}$) **sát nhất có thể** tới cặp chân `VDD`/`GND` của IC (mục tiêu khoảng cách pad-to-pad $\le 2\text{ mm}$); tụ bulk ($4.7\text{--}10\,\mu\text{F}$) đặt vòng ngoài ngay phía sau.
*   Bố trí sao cho dòng nguồn bắt buộc đi theo trình tự: `Via nguồn` $\to$ `Pad tụ lọc` $\to$ `Chân IC` (không rẽ nhánh trước tụ).

### `PLC-06` `[CRITICAL]` Bố trí khối Switching Power Supply (Buck & Boost)
*   Đặt **toàn bộ** linh kiện vòng lặp công suất (IC nguồn, $C_{\text{in}}$, cuộn cảm $L$, diode $D$, $C_{\text{out}}$, tụ bootstrap) trên **cùng một mặt (`F.Cu`)** bên trên mặt phẳng `GND` liền mạch (không đẩy sát mép mạch).
*   Thu gọn tối đa diện tích vòng lặp nóng (Hot Loops):
    *   **Buck:** Thu hẹp vòng đầu vào $C_{\text{in}} \to Q_{\text{HS}} \to D/Q_{\text{LS}} \to \text{GND}$ và nút `SW` nối IC--$D$--$L$.
    *   **Boost:** Thu hẹp vòng đầu ra $Q_{\text{SW}} \to D \to C_{\text{out}} \to \text{GND}$ và nút `SW` nối $L$--IC--$D$.
*   Đặt cầu chia áp hồi tiếp ($R_{\text{FB1}}, R_{\text{FB2}}, C_{\text{ff}}$) **ngay sát chân `FB` của IC**.
*   Nếu đặt nhiều cuộn cảm không bọc từ hoặc mạch lọc LC gần nhau, xoay trục cuộn cảm **vuông góc $90^\circ$** để triệt tiêu hỗ cảm.

### `PLC-07` `[CRITICAL]` Bố trí RAM DDR & Vùng quạt chân `BGA_FANOUT`
*   Đặt chip DRAM sát ngân hàng chân DDR của SoC (khoảng cách cạnh-tới-cạnh mục tiêu $10\text{--}25\text{ mm}$), xoay chip để các Byte Lane thoát chân thẳng tự nhiên.
*   **Fly-by đa chip:** Xếp thẳng hàng theo đúng trình tự luồng tín hiệu: **SoC $\to$ DRAM 0 $\to$ DRAM 1 $\to$ Cụm trở đầu cuối `VTT`** (đặt cụm trở trong phạm vi $5\text{--}10\text{ mm}$ ngay sau chip DRAM cuối cùng).
*   Đặt tụ gốm decoupling $100\text{ nF}$ (0201/0402) trên mặt đáy `B.Cu` ngay dưới bụng BGA của SoC/DRAM, tận dụng Via-in-Pad POFV để hạ tự cảm PDN.
*   **Tạo vùng ngoại lệ `BGA_FANOUT`:** Dùng `Place - Draw Rule Area` bao sát chu vi footprint BGA (mở rộng $1.0\text{ mm}$), bỏ chọn toàn bộ ô cấm (`Keep out`) và đặt tên vùng chính xác là **`BGA_FANOUT`** để `.kicad_dru` tự động nới lỏng khoảng cách thoát chân dưới bụng BGA mà vẫn ép giãn đủ chuẩn $3H$ ngay bên ngoài.

### `PLC-08` `[HIGH]` Bố trí Camera MIPI CSI-2
*   Đặt đầu nối FPC/B2B camera sát ngân hàng chân MIPI của SoC nhất có thể, xoay hướng cắm để thứ tự chân `CLK`, `D0..D3` chạy song song không bị đảo cặp `P/N` hay cắt chéo.
*   Đặt mảng diode ESD flow-through ngay sát sau chân đầu nối camera (cách $2\text{--}5\text{ mm}$).
*   Giữ đầu nối và hành lang dây MIPI cách tối thiểu $10\text{--}15\text{ mm}$ khỏi cuộn cảm SMPS, khối RF công suất lớn và đường `CAM_MCLK`.

### `PLC-09` `[HIGH]` Vùng cấm (Rule Areas / Keepouts) & Khoảng cách mép mạch
*   Tạo `Rule Areas` cấm đổ đồng, cấm đi dây và cấm đặt via trên đúng các lớp yêu cầu tại: vùng dưới ăng-ten PCB/chip RF, vùng dưới cuộn cảm hở từ (nếu datasheet yêu cầu), khu vực rơ-le và khe cách ly điện áp cao.
*   Giữ mọi linh kiện, đường mạch và vùng đồng cách `Edge.Cuts` tối thiểu $0.5\text{ mm}$ (khuyến nghị $0.5\text{--}1.0\text{ mm}$ cho mạch cắt V-cut và đường tốc độ cao).

---

## 3. ROUTING — Routing, Vias, SMPS, DDR, MIPI, DRC & Sign-Off Rules

### `RTG-01` `[HIGH]` Thứ tự ưu tiên định tuyến bắt buộc
1.  **Đợt 1 (Ưu tiên cao nhất):** Thạch anh/Clock, đường RF $50\,\Omega$, Camera MIPI CSI-2, RAM DDR (Byte Lanes + Fly-by `CLK`/`ADDR`/`CMD`), các cặp vi sai tốc độ cao (USB, Ethernet, HDMI, PCIe).
2.  **Đợt 2:** Tín hiệu Analog trở kháng cao (ADC, cảm biến, op-amp).
3.  **Đợt 3:** Vòng lặp nóng SMPS (`SW`, $C_{\text{in}}$, $C_{\text{out}}$) và mạng phân phối nguồn chính (PDN).
4.  **Đợt 4 (Sau cùng):** Tín hiệu Digital tốc độ thấp (GPIO, LED, UART, I2C chậm, nút nhấn, `EN`/`PGOOD`).

### `RTG-02` `[CRITICAL]` Toàn vẹn mặt phẳng tham chiếu & Đường hồi tiếp
*   **Cấm cắt rãnh Ground Plane** bên dưới bất kỳ đường tín hiệu nào. Đảm bảo mặt phẳng `GND` liền mạch cả **ngay bên dưới lẫn tràn rộng sang hai bên** đường tín hiệu.
*   **Cấm dây `GND` nối tiếp (daisy-chain)** giữa nhiều IC hay tụ lọc; mọi chân `GND` phải thả via ngắn trực tiếp xuống mặt phẳng `GND`.
*   Xóa bỏ hoàn toàn mọi **đảo đồng trôi nổi (floating copper)** trong Zone Properties; các mảnh đồng không thể bỏ phải khâu kín xuống `GND` bằng Stitching Vias.

### `RTG-03` `[HIGH]` Chống xuyên âm (Quy tắc $3H$ & Trực giao lớp)
*   Không đi dây bám sát giới hạn min-clearance của nhà máy khi còn không gian; rẽ quạt (fanout) tách rộng ngay khi thoát pad IC.
*   Áp dụng **Quy tắc $3H$**: Khoảng cách cạnh-tới-cạnh giữa hai đường tín hiệu tối thiểu bằng $3 \times H$ ($H$ là độ dày lớp điện môi tới mặt phẳng tham chiếu gần nhất; trên `3313` với $H = 0.0994\text{ mm} \implies 3H \approx 0.30\text{ mm}$, khuyến nghị đặt $0.35\text{ mm}$).
*   Rút ngắn tối đa đoạn dây chạy song song; trên mạch 6--8 lớp, các lớp tín hiệu băng qua vùng ảnh hưởng của nhau nên định tuyến theo hai phương **vuông góc $90^\circ$**.

### `RTG-04` `[CRITICAL]` Bảng độ rộng dây & Trở kháng kiểm soát (`JLC06161H-3313` & `JLC08161H-3313`)
Ghi nhớ tự cảm ký sinh tham chiếu của đường dây mảnh là $\approx 1\text{ nH/mm}$. Các đường nguồn đi trên lớp trong $0.5\text{ oz}$ phải tăng gấp đôi bề rộng hoặc dùng vùng đồng/plane theo IPC-2152.

| Cấu hình & Lớp KiCad | Kiểu đường truyền | $50\,\Omega$ SE ($W$) | $90\,\Omega$ Diff ($W/S$) | $100\,\Omega$ Diff ($W/S$) | $40\,\Omega$ SE / $80\,\Omega$ Diff (DDR4/LPDDR4) | Clearance ($\ge 3H$) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **6L & 8L — Lớp ngoài**<br>(`F.Cu`, `B.Cu`) | Microstrip ($1\text{ oz}$) | **$0.165\text{ mm}$** | **$0.145 / 0.127\text{ mm}$** | **$0.120 / 0.150\text{ mm}$** | $0.240\text{ mm}$ / $0.175 / 0.127\text{ mm}$ | $\ge 0.35\text{ mm}$ |
| **6L — Lớp trong**<br>(`In2.Cu`) | Asym. Stripline ($0.5\text{ oz}$) | **$0.130\text{ mm}$** | **$0.115 / 0.127\text{ mm}$** | **$0.100 / 0.150\text{ mm}$** | — | $\ge 0.35\text{ mm}$ |
| **8L — Lớp trong**<br>(`In2.Cu`, `In5.Cu`) | Asym. Stripline ($0.5\text{ oz}$) | **$0.115\text{ mm}$** | **$0.100 / 0.127\text{ mm}$** | **$0.090 / 0.165\text{ mm}$** | $0.175\text{ mm}$ / $0.125 / 0.127\text{ mm}$ | $\ge 0.35\text{ mm}$ |
| **Analog trở kháng cao** | Mọi lớp tín hiệu | $0.15\text{--}0.20\text{ mm}$ | — | — | — | $\ge 0.30\text{ mm}$ |
| **Digital thường / Nguồn** | Lớp ngoài $1\text{ oz}$ | Digital: $0.15\text{--}0.25\text{ mm}$<br>Power: $\ge 0.50\text{ mm}$ | — | — | — | Digital: $\ge 0.15\text{ mm}$<br>Power: $\ge 0.25\text{ mm}$ |

### `RTG-05` `[CRITICAL]` Quy chuẩn kỹ thuật Via (Inductance, OAR, Anti-Via-Wall & Via Stub)
1.  **Công thức Annular Ring thực tế (có bù khoan mạ $+0.10\text{ mm}$):**
    $$\text{OAR} = \frac{D_{\text{pad}} - (D_{\text{hole}} + 0.10\text{ mm})}{2} \ge 0.125\text{--}0.15\text{ mm}$$
    *   *Via chuẩn 2L/4L:* Pad $0.70\text{ mm}$ / Hole $0.30\text{ mm}$ (thu gọn: $0.65 / 0.25\text{ mm}$).
    *   *Via chuẩn 6L/8L JLCPCB:* Pad $0.55\text{ mm}$ / Hole $0.25\text{ mm}$ (mật độ cao BGA/HS: $0.45 / 0.20\text{ mm}$).
    *   *Via dòng lớn / Stitching:* Pad $0.90\text{ mm}$ / Hole $0.40\text{ mm}$.
2.  **Số lượng Via chịu dòng nguồn:** Tính an toàn $1.0\text{ A}$/via $0.30\text{ mm}$:
    $$N_{\text{via}} = \left\lceil \frac{I_{\max}}{1.0\text{ A}} \right\rceil$$
    Xếp theo lưới đều để không khoét rỗng mặt phẳng tham chiếu.
3.  **1 Via riêng cho mỗi Pad GND:** Mỗi chân mass của tụ decoupling, bộ lọc RF hay IC nối dây ngắn rộng xuống **via GND riêng** ngay cạnh pad; cấm gom nhiều tụ chung $1$ via.
4.  **Cấm "Via Wall" (Bức tường Via):** Khi chuyển lớp một bus nhiều đường, tuyệt đối không xếp các via thẳng hàng sát nhau làm anti-pad dính liền cắt đôi mặt phẳng `GND`. Bắt buộc xếp so le (stagger) sao cho luôn có dải đồng `GND` đi xuyên giữa mọi cặp via.
5.  **Transfer / Return Via khi đổi mặt phẳng tham chiếu:** Mỗi khi tín hiệu tốc độ cao chuyển lớp làm thay đổi lớp `GND` tham chiếu, bắt buộc đặt tối thiểu **$1$ GND Transfer Via ngay sát Signal Via** (và **$2$ GND Via đối xứng hai bên** với cặp vi sai). Trên mạch 6--8 lớp, Transfer/Stitching Via phải xuyên kết nối đồng bộ toàn bộ các lớp `GND`.
6.  **Kiểm soát Via Stub trên mạch 6--8 lớp:** Phần trụ đồng thừa của via xuyên lỗ cộng hưởng ngắn mạch tại tần số:
    $$f_{\text{stub}} = \frac{c}{4 \cdot L_{\text{stub}} \cdot \sqrt{\varepsilon_r}}$$
    Với tín hiệu $\ge 2.5\text{ Gbps}$ không dùng back-drilling, ưu tiên giữ trọn trên `F.Cu` ($0$ via) hoặc chuyển từ `F.Cu` xuống lớp sát đáy (`B.Cu`) để triệt tiêu stub.
7.  **Chống hút thiếc (Solder Wicking) & Thermal Pad:**
    *   Cấm via-in-pad trên linh kiện SMD thường (0402/0603) trừ vùng `BGA_FANOUT` sử dụng công nghệ POFV (miễn phí trên JLCPCB 6L/8L).
    *   Với `Exposed Thermal Pad` của QFN/MCU không dùng POFV: dùng via lỗ $\le 0.30\text{ mm}$ ($0.25\text{ mm}$ lý tưởng) xếp **so le theo chu vi pad**, để trống tâm pad giữ kem hàn.
8.  **Stitching Via & Via Fence ($\lambda/20$):** Khâu nối các lớp `GND` và bao quanh khối gây nhiễu / tuyến RF theo bước lưới tối đa:
    $$d_{\text{stitch}} \le \frac{c}{20 \cdot f_{\max} \cdot \sqrt{\varepsilon_r}}$$
    (Ví dụ $2.4\text{ GHz}$ trên FR-4 $\varepsilon_r = 4.29 \implies d_{\text{stitch}} \le 3.0\text{ mm}$).
9.  **Xóa Pad thừa lớp trong:** Sau khi đi dây xong, bắt buộc chạy `Tools - Remove Unused Pads` (giữ lại `Start and End Layers`), rồi nhấn `B` (`Refill All Zones`).

### `RTG-06` `[CRITICAL]` Quy tắc định tuyến khối SMPS (Buck & Boost)
*   **Nút chuyển mạch `SW` / `LX` ("Ngắn nhất, rộng vừa đủ, cấm phình to"):** Thoát chân IC bằng bề rộng pad, mở rộng ngay khi hết khoảng hở pad kế cận thành đoạn dây/polygon nhỏ vừa đủ chịu dòng đỉnh nối thẳng tới $L$ và $D$. Không đổ vùng `SW` quá rộng gây tăng tụ ký sinh $C_{\text{sw-gnd}}$ và bức xạ EMI.
*   **Ép dòng đi qua tụ lọc:** `VIN` đi thẳng **vào pad $C_{\text{in}}$ trước** rồi mới vào IC Buck hoặc cuộn cảm $L$ của Boost; `VOUT` cấp tải và đường sense hồi tiếp phải trích **sau pad $C_{\text{out}}$ cuối cùng**.
*   **Cách ly dây hồi tiếp `FB`:** Đi dây mảnh ($0.15\text{--}0.25\text{ mm}$) vòng tránh xa cuộn cảm $L$ và nút `SW` (có thể thả xuống lớp tín hiệu được che chắn bởi lớp `GND`).
*   **Cụm GND Via & Thermal Relief:** Đặt tối thiểu $2\text{+}$ via `GND` ngoài pad ngay sát chân mass của IC, $C_{\text{in}}$ và $C_{\text{out}}$. Dùng kết nối `Solid` cho vùng đồng công suất nhỏ và `Mounting Holes`; **bắt buộc bật `Thermal Relief`** cho linh kiện 0402/0603 (như tụ bootstrap) khi nối vào vùng đồng lớn để chống tombstoning.

### `RTG-07` `[CRITICAL]` Quy tắc định tuyến RAM DDR (Fly-by, Byte Lane & Length Matching)
*   **Đồng nhất lớp trong từng Byte Lane:** Mỗi Byte Lane (`DQ[0:7]`, `DM/DBI`, `DQS_P/N`) đi trọn vẹn trên cùng một tập lớp và cùng số lượng via (trên `JLC08161H-3313`: ví dụ `Byte 0` & `Byte 2` trên `In2.Cu`; `Byte 1` & `Byte 3` trên `F.Cu` hoặc `B.Cu`). Cấm tách `DQS` sang lớp khác với `DQ` của nó.
*   **Kiến trúc Fly-by (`CLK`, `ADDR`, `CMD`, `CTRL`):**
    *   Đi dạng chuỗi nối tiếp từ SoC lần lượt qua từng chip DRAM rồi kết thúc tại cụm điện trở `VTT`.
    *   **Nhánh rẽ (Stub) vào từng chip:** Giữ độ dài đoạn rẽ từ trục chính vào bi BGA $\le 1.5\text{--}2.0\text{ mm}$ (dùng Via-in-Pad POFV đâm thẳng lên bi BGA để triệt tiêu stub ngang).
    *   **Che chắn `CK_P/N`:** Ưu tiên đi trên `In2.Cu` (kẹp giữa $2$ lớp `GND`), giữ khoảng cách tối thiểu $4H$ ($\ge 0.40\text{ mm}$) tới mọi dây khác.
*   **Giãn cách chống xuyên âm DDR (Ngoài vùng `BGA_FANOUT`):**
    *   Trong cùng Byte Lane (intra-group): $\ge 2.5H\text{--}3H$ ($\ge 0.25\text{--}0.30\text{ mm}$).
    *   Giữa hai Byte Lane khác nhau hoặc giữa `DQ` với `ADDR/CMD`: $\ge 3.5H\text{--}4H$ ($\ge 0.35\text{--}0.40\text{ mm}$).
    *   Đường `DDR_VREF`: rộng $\ge 0.35\text{ mm}$, cách ly $\ge 0.50\text{ mm}$.
*   **Hình học bù chiều dài (Meander / Trombone):** Khe hở giữa hai cạnh uốn liền kề $\ge 3W\text{--}4W$; biên độ uốn $\ge 3W$; góc $45^\circ$ hoặc bo cung tròn. Bù lệch pha cặp vi sai (`P` vs `N`) ngay sát góc cua / vị trí phát sinh lệch.
*   **Bảng Dung sai Cân chiều dài DDR (Đã cộng `Die length` / Package Delay, đi cùng kiểu lớp):**

| Nhóm tín hiệu so sánh | Dung sai DDR3 / DDR3L | Dung sai DDR4 / LPDDR4 | Quy tắc thực thi |
| :--- | :---: | :---: | :--- |
| **`CK_P` vs `CK_N`** (Intra-pair) | $\pm 0.125\text{ mm}$ ($\le 1\text{ ps}$) | $\pm 0.10\text{--}0.125\text{ mm}$ ($\le 0.8\text{ ps}$) | Cân pha sát góc cua; đối xứng via tuyệt đối. |
| **`DQS_P` vs `DQS_N`** (Intra-pair) | $\pm 0.125\text{ mm}$ ($\le 1\text{ ps}$) | $\pm 0.10\text{--}0.125\text{ mm}$ ($\le 0.8\text{ ps}$) | Cân riêng trong từng Byte Lane. |
| **`DQ[0:7]`, `DM/DBI` vs `DQS`** (Cùng Byte) | $\pm 0.50\text{ mm}$ ($\pm 3.5\text{ ps}$) | $\pm 0.25\text{ mm}$ ($\pm 1.7\text{ ps}$) | Chọn dây dài nhất trong Byte làm mốc. |
| **`ADDR/CMD/CTRL` vs `CK`** (Tại mỗi chip) | $\pm 2.50\text{ mm}$ ($\pm 17\text{ ps}$) | $\pm 1.00\text{--}1.25\text{ mm}$ ($\pm 8\text{ ps}$) | LPDDR4 trên $3200\text{ MT/s}$: siết về $\pm 0.50\text{ mm}$. |
| **`DQS` vs `CK`** (Write Leveling) | $L_{\text{DQS}} \le L_{\text{CK}}$ ($-15$ đến $+5\text{ mm}$) | $L_{\text{DQS}} \le L_{\text{CK}}$ (theo SoC) | Giữ tuyến `CK` dài hơn hoặc bằng `DQS` tại mỗi chip. |

### `RTG-08` `[CRITICAL]` Quy tắc định tuyến Camera MIPI CSI-2 (D-PHY v1.2 / v2.1)
*   **Chọn lớp ưu tiên trên `JLC08161H-3313` (Trở kháng $100\,\Omega \pm 10\%$ Diff):**
    *   *Ưu tiên 1 — Lớp `F.Cu` ($0$ Via):* $W/S = 0.120 / 0.150\text{ mm}$ (tham chiếu `In1.Cu` GND). Loại bỏ hoàn toàn suy hao via và via stub.
    *   *Ưu tiên 2 — Lớp `In2.Cu` (Dual-GND Stripline):* $W/S = 0.090 / 0.165\text{ mm}$ (kẹp giữa `In1.Cu` & `In3.Cu` GND). Dùng khi cần che chắn EMI tối đa.
    *   *Cấm tuyệt đối:* Không định tuyến MIPI CSI-2 trên `In5.Cu` (tránh tham chiếu vào lớp nguồn `In4.Cu`).
*   **Giới hạn Via, Đối xứng & Stub:** Tối đa $2$ via/đường (lý tưởng $0$ via). Hai via cặp `P/N` đặt đối xứng tuyệt đối kèm $2$ GND Transfer Via đối xứng sát hai bên (khoảng cách tâm $0.5\text{--}0.8\text{ mm}$). Nếu chạy $\ge 2.5\text{ Gbps/lane}$, giữ trọn trên `F.Cu` ($0$ via) hoặc chuyển `F.Cu` $\to$ `B.Cu` ($0$ stub).
*   **Khoảng cách chống xuyên âm & Tách cặp:**
    *   Giữa các cặp MIPI liền kề: $\ge 3.5H\text{--}4H$ ($\ge 0.35\text{--}0.40\text{ mm}$).
    *   Giữa MIPI và nguồn nhiễu ngoài (`CAM_MCLK`, DDR, USB, SMPS, RF): $\ge 5H$ ($\ge 0.50\text{ mm}$).
    *   Đoạn tách cặp (uncoupled length) tại chân BGA, đầu nối FPC, diode ESD: $\le 2.5\text{ mm}$.
*   **Bảng Dung sai Skew & Giới hạn Chiều dài MIPI CSI-2:**

| Thông số kiểm định | D-PHY v1.2 ($\le 1.5\text{ Gbps/lane}$) | D-PHY v2.1 ($2.5\text{ Gbps/lane}$) | Quy tắc thực thi trên KiCad |
| :--- | :---: | :---: | :--- |
| **Intra-pair Skew (`P` vs `N`)** | $\le 0.15\text{ mm}$ (mục tiêu $\le 0.10\text{ mm}$) | $\le 0.10\text{ mm}$ ($\approx 0.65\text{ ps}$) | Dùng `Tune Differential Pair Skew` (`9`) bù sát góc cua. |
| **Inter-pair Skew (`D0..D3` vs `CLK`)** | $\le 1.00\text{--}1.50\text{ mm}$ ($\approx 7\text{--}10\text{ ps}$) | $\le 0.50\text{--}0.75\text{ mm}$ ($\approx 3.5\text{--}5\text{ ps}$) | Mọi lane đi cùng $1$ lớp; dùng `Tune Differential Pair Length` (`8`). |
| **Tổng chiều dài (PCB + cáp FPC)** | Khuyến nghị $\le 100\text{ mm}$ (max $150\text{ mm}$) | Khuyến nghị $\le 80\text{ mm}$ (max $120\text{ mm}$) | Trừ sẵn chiều dài cáp FPC ra khỏi ngân sách PCB. |

### `RTG-09` `[STANDARD]` Đổ đồng mặt phẳng & Cân bằng đồng (Zone Properties)
*   Cấu hình chuẩn cho các mặt phẳng `GND` lớp trong: `Clearance = 0.30 mm`, `Min Width = 0.15 mm`, `Thermal Spoke Width = 0.25 mm`, `Thermal Gap = 0.40 mm`.
*   Nếu đổ đồng `GND` trên lớp ngoài (`F.Cu`/`B.Cu`) để cân bằng đồng, bắt buộc giữ khoảng cách vùng đồng tới đường RF/High-Speed tối thiểu $3H$ ($\ge 0.35\text{ mm}$) hoặc vẽ Keepout quanh đường RF $50\,\Omega$, và khâu kín bằng Stitching Vias.

### `RTG-10` `[CRITICAL]` Bảng Net Classes & Bộ File Custom DRC (`.kicad_dru`) KiCad 8/9

#### A. Bảng ánh xạ Net Classes tổng hợp (`Board Setup - Net Classes`)

| Tên Net Class | Clearance | Track Width (mặc định lớp ngoài) | Via Size / Drill | Diff Pair Width / Gap | Áp dụng |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `Default` | $0.15\text{ mm}$ | $0.15\text{ mm}$ | $0.55 / 0.25\text{ mm}$ | — | GPIO, UART, I2C, SPI chậm |
| `ANALOG_HI_Z` | $0.30\text{ mm}$ | $0.18\text{ mm}$ | $0.55 / 0.25\text{ mm}$ | — | ADC, cảm biến, Op-Amp |
| `POWER_RAIL` | $0.25\text{ mm}$ | $0.50\text{ mm}$ | $0.65 / 0.30\text{ mm}$ | — | `VBAT`, `5V`, `3V3`, `1V8`, `VDDQ` |
| `SMPS_SW` | $0.35\text{ mm}$ | $0.50\text{ mm}$ | $0.65 / 0.30\text{ mm}$ | — | Nút chuyển mạch `SW`/`LX` |
| `SMPS_FB` | $0.40\text{ mm}$ | $0.18\text{ mm}$ | $0.55 / 0.25\text{ mm}$ | — | Hồi tiếp `FB`, `VSENSE` |
| `IMP_50_SE` | $0.35\text{ mm}$ | $0.165\text{ mm}$ | $0.45 / 0.20\text{ mm}$ | — | RF $50\,\Omega$, Clock, SDIO |
| `DIFF_90_USB` | $0.35\text{ mm}$ | $0.145\text{ mm}$ | $0.45 / 0.20\text{ mm}$ | $0.145 / 0.127\text{ mm}$ | USB 2.0/3.0 |
| `DIFF_100_HS` | $0.35\text{ mm}$ | $0.120\text{ mm}$ | $0.45 / 0.20\text{ mm}$ | $0.120 / 0.150\text{ mm}$ | Ethernet, HDMI, PCIe |
| `DDR_DQ_B0..B3`, `DDR_CMD` | $0.25\text{ mm}$ | $0.165\text{ mm}$ | $0.45 / 0.20\text{ mm}$ | — | Bus dữ liệu & địa chỉ/lệnh DDR |
| `DDR_CLK`, `DDR_DQS` | $0.40\text{ mm}$ | $0.120\text{ mm}$ | $0.45 / 0.20\text{ mm}$ | $0.120 / 0.150\text{ mm}$ | Xung nhịp & Strobe vi sai DDR |
| `DDR_VREF` | $0.50\text{ mm}$ | $0.35\text{ mm}$ | $0.55 / 0.25\text{ mm}$ | — | Điện áp chuẩn DDR |
| `MIPI_CSI` | $0.40\text{ mm}$ | $0.120\text{ mm}$ | $0.45 / 0.20\text{ mm}$ | $0.120 / 0.150\text{ mm}$ | Camera MIPI CSI-2 (`CLK` & `D0..D3`) |

#### B. Template `.kicad_dru` cho Mạch 6 lớp JLCPCB (`JLC06161H-3313`)

```lisp
(version 1)

# ==============================================================================
# JLCPCB 6-LAYER STANDARD IMPEDANCE STACKUP (JLC06161H-3313, 1.6mm, 1oz/0.5oz)
# Stackup: F.Cu(SIG) / In1.Cu(GND) / In2.Cu(SIG) / In3.Cu(GND) / In4.Cu(GND) / B.Cu(SIG+PWR)
# ==============================================================================

(rule "JLCPCB_6L_Base_DFM"
    (constraint track_width (min 0.09mm))
    (constraint clearance (min 0.09mm))
    (constraint hole_size (min 0.20mm))
    (constraint via_diameter (min 0.45mm))
    (constraint annular_width (min 0.125mm))
    (constraint silk_clearance (min 0.15mm))
)

(rule "Edge_Copper_Clearance"
    (constraint edge_clearance (min 0.50mm))
)

(rule "Anti_Via_Wall_NonGND"
    (constraint hole_to_hole (min 0.55mm))
    (condition "A.Type == 'Via' && B.Type == 'Via' && A.NetName != 'GND' && B.NetName != 'GND'")
)

(rule "BGA_POFV_Via_In_Pad_Allow"
    (priority 20)
    (constraint hole_to_hole (min 0.25mm))
    (constraint clearance (min 0.09mm))
    (condition "(A.Type == 'Via' && B.Type == 'Pad' && B.insideArea('BGA_FANOUT')) || (A.Type == 'Via' && B.Type == 'Via' && A.insideArea('BGA_FANOUT'))")
)

(rule "Anti_Solder_Wicking_Standard_SMD"
    (priority 10)
    (constraint clearance (min 0.18mm))
    (condition "A.Type == 'Via' && B.Type == 'Pad' && B.Pad_Type == 'SMD' && A.Net == B.Net && !B.insideArea('BGA_FANOUT')")
)

(rule "Allow_QFN_Thermal_Pad_Vias"
    (priority 25)
    (constraint clearance (min 0.0mm))
    (condition "A.Type == 'Via' && B.Pad_Type == 'SMD' && B.Pin_Name == 'EP'")
)

# --- TRO KHANG LOP NGOAI (F.Cu, B.Cu - Microstrip 1oz) ---
(rule "6L_Outer_50_Ohm_SE"
    (constraint track_width (min 0.155mm) (opt 0.165mm) (max 0.175mm))
    (condition "A.NetClass == 'IMP_50_SE' && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "6L_Outer_90_Ohm_Diff"
    (constraint track_width (min 0.135mm) (opt 0.145mm) (max 0.160mm))
    (constraint diff_pair_gap (min 0.120mm) (opt 0.127mm) (max 0.155mm))
    (condition "A.NetClass == 'DIFF_90_USB' && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "6L_Outer_100_Ohm_Diff"
    (constraint track_width (min 0.110mm) (opt 0.120mm) (max 0.130mm))
    (constraint diff_pair_gap (min 0.127mm) (opt 0.150mm) (max 0.160mm))
    (condition "(A.NetClass == 'DIFF_100_HS' || A.NetClass == 'MIPI_CSI') && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

# --- TRO KHANG LOP TRONG (In2.Cu - Stripline 0.5oz) ---
(rule "6L_Inner_50_Ohm_SE"
    (constraint track_width (min 0.120mm) (opt 0.130mm) (max 0.140mm))
    (condition "A.NetClass == 'IMP_50_SE' && A.Layer == 'In2.Cu'")
)

(rule "6L_Inner_90_Ohm_Diff"
    (constraint track_width (min 0.110mm) (opt 0.115mm) (max 0.125mm))
    (constraint diff_pair_gap (min 0.120mm) (opt 0.127mm) (max 0.155mm))
    (condition "A.NetClass == 'DIFF_90_USB' && A.Layer == 'In2.Cu'")
)

(rule "6L_Inner_100_Ohm_Diff"
    (constraint track_width (min 0.095mm) (opt 0.100mm) (max 0.110mm))
    (constraint diff_pair_gap (min 0.140mm) (opt 0.150mm) (max 0.160mm))
    (condition "(A.NetClass == 'DIFF_100_HS' || A.NetClass == 'MIPI_CSI') && A.Layer == 'In2.Cu'")
)

# --- QUY TAC 3H, ANALOG, POWER & SMPS ---
(rule "HighSpeed_3H_Isolation"
    (constraint clearance (min 0.35mm))
    (condition "(A.NetClass == 'IMP_50_SE' || A.NetClass == 'DIFF_90_USB' || A.NetClass == 'DIFF_100_HS' || A.NetClass == 'MIPI_CSI') && A.Net != B.Net && !A.isCoupledDiffPair(B) && !A.insideArea('BGA_FANOUT')")
)

(rule "Analog_3H_Clearance"
    (constraint clearance (min 0.30mm))
    (condition "A.NetClass == 'ANALOG_HI_Z' && A.Net != B.Net")
)

(rule "Power_Rail_Min_Width"
    (constraint track_width (min 0.40mm))
    (condition "A.NetClass == 'POWER_RAIL' && !A.insideArea('BGA_FANOUT')")
)

(rule "SMPS_Switch_Node_Isolation"
    (constraint clearance (min 0.35mm))
    (condition "A.NetClass == 'SMPS_SW' && A.Net != B.Net")
)

(rule "SMPS_Feedback_Shielding"
    (constraint clearance (min 0.40mm))
    (condition "A.NetClass == 'SMPS_FB' && (B.NetClass == 'SMPS_SW' || B.NetClass == 'IMP_50_SE')")
)
```

#### C. Template `.kicad_dru` hoàn chỉnh cho Mạch 8 lớp JLCPCB (`JLC08161H-3313` + DDR + MIPI CSI-2)

```lisp
(version 1)

# ==============================================================================
# JLCPCB 8-LAYER STANDARD IMPEDANCE STACKUP (JLC08161H-3313, 1.6mm, 1oz/0.5oz)
# Stackup: F.Cu(SIG)/In1(GND)/In2(SIG)/In3(GND)/In4(PWR)/In5(SIG)/In6(GND)/B.Cu(SIG)
# Includes: Base DFM, POFV BGA, 50/90/100 Ohm, SMPS, DDR3/DDR4 & MIPI CSI-2
# ==============================================================================

# --- 1. GIOI HAN GIA CONG CO BAN (JLCPCB 8L DFM) ---
(rule "JLCPCB_8L_Base_DFM"
    (constraint track_width (min 0.09mm))
    (constraint clearance (min 0.09mm))
    (constraint hole_size (min 0.20mm))
    (constraint via_diameter (min 0.45mm))
    (constraint annular_width (min 0.125mm))
    (constraint silk_clearance (min 0.15mm))
)

(rule "Edge_Copper_Clearance"
    (constraint edge_clearance (min 0.50mm))
)

# --- 2. CHONG "VIA WALL", BGA POFV FANOUT & CHONG HUT THIEC ---
(rule "Anti_Via_Wall_NonGND"
    (constraint hole_to_hole (min 0.55mm))
    (condition "A.Type == 'Via' && B.Type == 'Via' && A.NetName != 'GND' && B.NetName != 'GND'")
)

(rule "BGA_POFV_Via_In_Pad_Allow"
    (priority 20)
    (constraint hole_to_hole (min 0.25mm))
    (constraint clearance (min 0.09mm))
    (condition "(A.Type == 'Via' && B.Type == 'Pad' && B.insideArea('BGA_FANOUT')) || (A.Type == 'Via' && B.Type == 'Via' && A.insideArea('BGA_FANOUT'))")
)

(rule "Anti_Solder_Wicking_Standard_SMD"
    (priority 10)
    (constraint clearance (min 0.18mm))
    (condition "A.Type == 'Via' && B.Type == 'Pad' && B.Pad_Type == 'SMD' && A.Net == B.Net && !B.insideArea('BGA_FANOUT')")
)

(rule "Allow_QFN_Thermal_Pad_Vias"
    (priority 25)
    (constraint clearance (min 0.0mm))
    (condition "A.Type == 'Via' && B.Pad_Type == 'SMD' && B.Pin_Name == 'EP'")
)

# --- 3. TRO KHANG CHUNG LOP NGOAI & LOP TRONG ---
(rule "8L_Outer_50_Ohm_SE"
    (constraint track_width (min 0.155mm) (opt 0.165mm) (max 0.175mm))
    (condition "A.NetClass == 'IMP_50_SE' && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "8L_Outer_90_Ohm_Diff"
    (constraint track_width (min 0.135mm) (opt 0.145mm) (max 0.160mm))
    (constraint diff_pair_gap (min 0.120mm) (opt 0.127mm) (max 0.155mm))
    (condition "A.NetClass == 'DIFF_90_USB' && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "8L_Outer_100_Ohm_Diff"
    (constraint track_width (min 0.110mm) (opt 0.120mm) (max 0.130mm))
    (constraint diff_pair_gap (min 0.127mm) (opt 0.150mm) (max 0.160mm))
    (condition "A.NetClass == 'DIFF_100_HS' && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "8L_Inner_50_Ohm_SE"
    (constraint track_width (min 0.108mm) (opt 0.115mm) (max 0.125mm))
    (condition "A.NetClass == 'IMP_50_SE' && (A.Layer == 'In2.Cu' || A.Layer == 'In5.Cu')")
)

(rule "8L_Inner_90_Ohm_Diff"
    (constraint track_width (min 0.095mm) (opt 0.100mm) (max 0.110mm))
    (constraint diff_pair_gap (min 0.120mm) (opt 0.127mm) (max 0.155mm))
    (condition "A.NetClass == 'DIFF_90_USB' && (A.Layer == 'In2.Cu' || A.Layer == 'In5.Cu')")
)

(rule "8L_Inner_100_Ohm_Diff"
    (constraint track_width (min 0.090mm) (opt 0.090mm) (max 0.098mm))
    (constraint diff_pair_gap (min 0.155mm) (opt 0.165mm) (max 0.180mm))
    (condition "A.NetClass == 'DIFF_100_HS' && (A.Layer == 'In2.Cu' || A.Layer == 'In5.Cu')")
)

# --- 4. QUY TAC 3H & NOI LONG VUNG THOAT CHAN BGA ---
(rule "HighSpeed_3H_Isolation"
    (constraint clearance (min 0.35mm))
    (condition "(A.NetClass == 'IMP_50_SE' || A.NetClass == 'DIFF_90_USB' || A.NetClass == 'DIFF_100_HS') && A.Net != B.Net && !A.isCoupledDiffPair(B) && !A.insideArea('BGA_FANOUT')")
)

(rule "HighSpeed_BGA_Breakout_Clearance"
    (priority 15)
    (constraint clearance (min 0.12mm))
    (condition "(A.NetClass == 'IMP_50_SE' || A.NetClass == 'DIFF_90_USB' || A.NetClass == 'DIFF_100_HS' || A.NetClass == 'MIPI_CSI' || A.NetClass == 'DDR_CLK' || A.NetClass == 'DDR_DQS' || A.NetClass == 'DDR_CMD' || A.NetClass == 'DDR_DQ_B0' || A.NetClass == 'DDR_DQ_B1' || A.NetClass == 'DDR_DQ_B2' || A.NetClass == 'DDR_DQ_B3') && A.Net != B.Net && !A.isCoupledDiffPair(B) && A.insideArea('BGA_FANOUT')")
)

# --- 5. NGUON, ANALOG & SMPS ---
(rule "Analog_3H_Clearance"
    (constraint clearance (min 0.30mm))
    (condition "A.NetClass == 'ANALOG_HI_Z' && A.Net != B.Net")
)

(rule "Power_Rail_Min_Width"
    (constraint track_width (min 0.40mm))
    (condition "A.NetClass == 'POWER_RAIL' && !A.insideArea('BGA_FANOUT')")
)

(rule "SMPS_Switch_Node_Isolation"
    (constraint clearance (min 0.35mm))
    (condition "A.NetClass == 'SMPS_SW' && A.Net != B.Net")
)

(rule "SMPS_Feedback_Shielding"
    (constraint clearance (min 0.40mm))
    (condition "A.NetClass == 'SMPS_FB' && (B.NetClass == 'SMPS_SW' || B.NetClass == 'IMP_50_SE')")
)

# --- 6. RAM DDR3/DDR4 (MAC DINH 50 OHM SE / 100 OHM DIFF) ---
(rule "DDR_SE_Outer_50_Ohm"
    (constraint track_width (min 0.155mm) (opt 0.165mm) (max 0.175mm))
    (condition "(A.NetClass == 'DDR_DQ_B0' || A.NetClass == 'DDR_DQ_B1' || A.NetClass == 'DDR_DQ_B2' || A.NetClass == 'DDR_DQ_B3' || A.NetClass == 'DDR_CMD') && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "DDR_SE_Inner_50_Ohm"
    (constraint track_width (min 0.108mm) (opt 0.115mm) (max 0.125mm))
    (condition "(A.NetClass == 'DDR_DQ_B0' || A.NetClass == 'DDR_DQ_B1' || A.NetClass == 'DDR_DQ_B2' || A.NetClass == 'DDR_DQ_B3' || A.NetClass == 'DDR_CMD') && (A.Layer == 'In2.Cu' || A.Layer == 'In5.Cu')")
)

(rule "DDR_Diff_Outer_100_Ohm"
    (constraint track_width (min 0.110mm) (opt 0.120mm) (max 0.130mm))
    (constraint diff_pair_gap (min 0.127mm) (opt 0.150mm) (max 0.160mm))
    (constraint diff_pair_uncoupled (max 2.50mm))
    (condition "(A.NetClass == 'DDR_CLK' || A.NetClass == 'DDR_DQS') && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "DDR_Diff_Inner_100_Ohm"
    (constraint track_width (min 0.090mm) (opt 0.090mm) (max 0.098mm))
    (constraint diff_pair_gap (min 0.155mm) (opt 0.165mm) (max 0.180mm))
    (constraint diff_pair_uncoupled (max 2.50mm))
    (condition "(A.NetClass == 'DDR_CLK' || A.NetClass == 'DDR_DQS') && (A.Layer == 'In2.Cu' || A.Layer == 'In5.Cu')")
)

(rule "DDR_IntraByte_Spacing"
    (constraint clearance (min 0.25mm))
    (condition "A.NetClass == B.NetClass && (A.NetClass == 'DDR_DQ_B0' || A.NetClass == 'DDR_DQ_B1' || A.NetClass == 'DDR_DQ_B2' || A.NetClass == 'DDR_DQ_B3' || A.NetClass == 'DDR_CMD') && A.Net != B.Net && !A.insideArea('BGA_FANOUT')")
)

(rule "DDR_InterGroup_And_CLK_Spacing"
    (constraint clearance (min 0.40mm))
    (condition "((A.NetClass == 'DDR_CLK' && !A.isCoupledDiffPair(B)) || (A.NetClass == 'DDR_CMD' && B.NetClass != 'DDR_CMD')) && A.Net != B.Net && !A.insideArea('BGA_FANOUT')")
)

(rule "DDR_VREF_Protection"
    (constraint track_width (min 0.35mm))
    (constraint clearance (min 0.50mm))
    (condition "A.NetClass == 'DDR_VREF' && A.Net != B.Net && !A.insideArea('BGA_FANOUT')")
)

(rule "DDR_Diff_IntraPair_Skew"
    (constraint skew (max 0.125mm))
    (condition "A.NetClass == 'DDR_CLK' || A.NetClass == 'DDR_DQS'")
)

(rule "DDR_ByteLane_Length_Match"
    (constraint skew (max 0.25mm))
    (condition "A.NetClass == 'DDR_DQ_B0' || A.NetClass == 'DDR_DQ_B1' || A.NetClass == 'DDR_DQ_B2' || A.NetClass == 'DDR_DQ_B3'")
)

# --- 7. CAMERA MIPI CSI-2 ---
(rule "MIPI_CSI_Outer_100_Ohm"
    (constraint track_width (min 0.110mm) (opt 0.120mm) (max 0.130mm))
    (constraint diff_pair_gap (min 0.140mm) (opt 0.150mm) (max 0.160mm))
    (constraint diff_pair_uncoupled (max 2.50mm))
    (condition "A.NetClass == 'MIPI_CSI' && (A.Layer == 'F.Cu' || A.Layer == 'B.Cu')")
)

(rule "MIPI_CSI_Inner_100_Ohm"
    (constraint track_width (min 0.090mm) (opt 0.090mm) (max 0.098mm))
    (constraint diff_pair_gap (min 0.155mm) (opt 0.165mm) (max 0.180mm))
    (constraint diff_pair_uncoupled (max 2.50mm))
    (condition "A.NetClass == 'MIPI_CSI' && A.Layer == 'In2.Cu'")
)

(rule "MIPI_CSI_Disallow_In5_PWR_Ref"
    (constraint disallow track)
    (condition "A.NetClass == 'MIPI_CSI' && A.Layer == 'In5.Cu'")
)

(rule "MIPI_CSI_Via_And_Length_Limit"
    (constraint via_count (max 2))
    (constraint length (max 120.0mm))
    (condition "A.NetClass == 'MIPI_CSI'")
)

(rule "MIPI_CSI_InterPair_Skew"
    (constraint skew (max 1.00mm))
    (condition "A.NetClass == 'MIPI_CSI'")
)

(rule "MIPI_CSI_InterLane_4H_Clearance"
    (constraint clearance (min 0.40mm))
    (condition "A.NetClass == 'MIPI_CSI' && B.NetClass == 'MIPI_CSI' && A.Net != B.Net && !A.isCoupledDiffPair(B) && !A.insideArea('BGA_FANOUT')")
)

(rule "MIPI_CSI_External_Aggressor_5H"
    (constraint clearance (min 0.50mm))
    (condition "A.NetClass == 'MIPI_CSI' && B.NetClass != 'MIPI_CSI' && !A.insideArea('BGA_FANOUT')")
)
```

### `RTG-11` `[CRITICAL]` Cổng kiểm định cuối cùng (Sign-Off Gate)
AI Agent chỉ được phép kết luận hoàn thành thiết kế khi vượt qua đủ $8$ hạng mục kiểm định sau:
1.  **Xóa Pad thừa & Đổ lại vùng đồng:** Chạy `Tools - Remove Unused Pads` (giữ `Start and End Layers`), sau đó `Refill All Zones` (`B`). Kiểm tra trực quan mọi lớp `GND` (`In1.Cu`, `In3.Cu`, `In4.Cu`/`In6.Cu`) không bị khe cắt và không còn đảo đồng trôi nổi.
2.  **Kiểm định DRC đạt 0 Errors:** Xử lý triệt để toàn bộ lỗi `Unconnected`, `Clearance`, `Annular width`, `Copper-to-edge`, `Skew`, `Via count`, `Courtyard overlap` và `Silkscreen clipped`.
3.  **Audit High-Speed (DDR & MIPI):** Xác nhận đồng nhất kiểu lớp (Microstrip vs. Stripline) trong từng DDR Byte Lane và toàn bộ bus MIPI CSI-2; rà soát đủ `GND Transfer Via` tại mọi điểm chuyển lớp; kiểm tra `Via Stub` và đối chiếu độ trễ đã cộng `Die length`.
4.  **Audit SMPS & Via Wall:** Xác nhận nút `SW` ngắn gọn, dây `FB` cách ly hoàn toàn, không có bức tường Via cắt mặt phẳng `GND` và vùng ngoại lệ `BGA_FANOUT` bao đúng phạm vi BGA.
5.  **Hoàn thiện Silkscreen:** Căn chỉnh gọn gàng, không đè lên pad hàn/lỗ khoan, rõ cực tính (Pin 1, `+`, cực diode/tụ hóa) và mã phiên bản bo mạch.
6.  **Kiểm tra 3D STEP:** Rà soát trên `3D Viewer` xác nhận không va chạm cơ khí giữa linh kiện cao, đầu nối liền kề, tản nhiệt và vỏ hộp.
7.  **Đối chiếu tỷ lệ $1:1$:** Xác nhận mọi footprint tự tạo khớp hoàn toàn bản vẽ cơ khí datasheet (xuất PDF $1:1$ đối chiếu thực tế).
8.  **Đóng gói hồ sơ sản xuất đầy đủ:** Xuất đồng bộ Gerber, Drill (tách riêng `PTH` và `NPTH`), BOM (đủ `MPN` và trạng thái `DNP`), file tọa độ lắp ráp CPL, bản vẽ lắp ráp `F.Fab`/`B.Fab` PDF và file **`impedance_control.txt`** (ghi rõ mã stackup như `JLC06161H-3313` / `JLC08161H-3313`, tùy chọn `POFV Via-in-Pad` + `ENIG`, mục tiêu $\Omega \pm 10\%$, lớp đi dây, lớp tham chiếu, bề rộng $W$ và khe hở $S$ đã xác thực lần cuối trên JLCPCB Impedance Calculator).