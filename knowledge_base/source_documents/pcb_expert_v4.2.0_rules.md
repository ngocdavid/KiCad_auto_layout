# KICAD PCB DESIGN RULES (v4.2 — KiCad 8 / 9 / 10)

**Mục đích:** Bộ quy tắc chuẩn hóa dành cho AI Agent thiết kế, bố trí linh kiện, đi dây và kiểm định mạch in chuyên nghiệp trên **KiCad 8 / 9 / 10** (hỗ trợ đầy đủ mạch **2, 4, 6, 8+ lớp** theo chuẩn gia công **JLCPCB / PCBWay**).

**Nguồn tri thức tổng hợp (36 video chuyên sâu + chuẩn công nghiệp IPC / JEDEC / MIPI / IEC 61000-4-2):**
- *Nền tảng Layout, EMC & KiCad Setup (7 video):* Hans Rosenberg (Part 1), Altium Academy / Phil's Lab (Top 5 Mistakes), Sentineo Embedded Electronics, made by morten, Sierra Circuits, Dustin Watts, Abrar Faysal.
- *Stackup, Via, RF & Switching Power Supply (8 video):* Hans Rosenberg (Parts 2, 3, 6), Phil's Lab (#25, #56, #60 Buck, #106 Boost, #128 STM32WB KiCad 4L).
- *Trường điện từ & Dòng hồi tiếp (1 bài giảng kinh điển):* Rick Hartley (*How to Achieve Proper Grounding*).
- *Thiết kế BGA, POFV & HDI Microvia (5 video):* Phil's Lab (#95, #107), Altium Academy (Zach Peterson BGA, Phil's Lab FPGA PDN), Robert Feranec & Exception PCB (Via-in-Pad & BGA Fanout).
- *Mạng cấp nguồn PDN & Anti-Resonance (7 video):* Eric Bogatin & Robert Feranec (Decoupling Values, Power Planes vs Tracks, PDN Parts 1–3 cùng Florian Hämmerle), Steve Sandler (Keysight/Picotest Flat Impedance), Phil's Lab (#161 PDN Measurements).
- *EMC/EMI phòng đo, Bảo vệ ESD/TVS & Cổng USB-C / Ethernet / CAN-FD (8 video):* Keith Armstrong & Robert Feranec (EMC Tips), All Electronics Channel (Spectrum Analyzer EMI Troubleshooting), Phil's Lab (#75 ESD/TVS, #104 USB-C PD, #143 Gigabit Ethernet), TI Precision Labs (USB Layout), Altium Academy (Zach Peterson Ethernet Grounding), Spectrum Speak (CAN/Ethernet Mode Conversion & CMRR).

---

## 0. Tám Tiên Đề Vật Lý Nền Tảng (Luật Gốc Cho AI Agent)

Mọi quyết định thiết kế đều phải suy ra từ 8 tiên đề vật lý sau — không áp dụng máy móc mẹo vặt lỗi thời:

1. **Năng lượng truyền trong điện môi, không truyền trong đồng (Rick Hartley):** Năng lượng tín hiệu và năng lượng nguồn lan truyền dưới dạng sóng điện từ ($E, H$) trong lớp nhựa **FR-4** kẹp giữa đường dây và mặt phẳng tham chiếu; đồng chỉ là ống dẫn sóng (waveguide).
2. **Dòng thuận và dòng hồi tiếp hình thành đồng thời:** Ở DC ($j\omega L = 0$), dòng hồi tiếp đi theo đường điện trở nhỏ nhất (tỏa rộng). Khi tần số vượt quá dải âm thanh (**$> 20\text{ kHz}$**, tuyệt đối trên **$1\text{ MHz}$**), cảm kháng $j\omega L$ chi phối khiến **100% dòng hồi tiếp tự bó sát ngay bên dưới đường tín hiệu**.
3. **Băng thông phụ thuộc Rise Time ($t_r$), không phụ thuộc tần số Clock:**
   $$f_{\max}\text{ (GHz)} \approx \frac{0.5}{t_r\text{ (ns)}}$$
   Đường mạch phải kiểm soát trở kháng khi chiều dài vượt quá $\lambda_{\text{dielectric}} / 12$.
4. **Khoảng cách quyết định tự cảm mạnh hơn kích thước đồng (Proximity beats Size):** Tự cảm tỷ lệ với thể tích vùng chứa từ trường ($1\text{ nH/mm}$ cho dây mảnh và via xuyên mạch). Thu mỏng điện môi $H$ và ép sát cặp dây/via Power–GND giảm tự cảm hiệu quả gấp nhiều lần việc tăng bề rộng đồng.
5. **Tách bạch Earth Ground, Chassis và Signal Reference:** Nối đất (Earth) chỉ dùng cho an toàn điện; vỏ kim loại (Chassis) là lồng Faraday (áp giáp cáp nối $360^\circ$ vào Chassis, cấm nối vào GND tín hiệu); mặt phẳng GND trên PCB là đường hồi tiếp có trở kháng hữu hạn (không phải điểm $0\text{ V}$ lý tưởng hay "bể xả nhiễu").
6. **Nhìn ngược từ chân `VCC` của IC ra nguồn (Eric Bogatin & Steve Sandler):** Thiết kế PDN dựa trên trở kháng mục tiêu:
   $$Z_{\text{target}} = \frac{\Delta V_{\text{allow}}}{\Delta I_{\text{max}}}$$
   Phía trên tần số tự cộng hưởng (SRF), mọi tụ đều biến thành cuộn cảm; ghép nhiều tụ khác bậc thập phân gây **Parallel Anti-Resonance** khuếch đại nhiễu rung áp.
7. **Dòng chế độ chung (Common-Mode) chi phối bức xạ EMI:** Chỉ **$2.5\,\mu\text{A}$** dòng common-mode rò ra cáp có thể làm trượt chuẩn Class B; ở $100\text{ MHz}$, dòng common-mode bức xạ hiệu quả gấp **$1000\times$ ($60\text{ dB}$)** so với dòng vi sai cùng biên độ.
8. **Microstrip nhanh hơn Stripline ~17%:** Trên `JLC08161H-3313`, trễ truyền dẫn lớp ngoài là **$5.87\text{ ps/mm}$**, lớp trong là **$6.87\text{ ps/mm}$** và mỗi via thêm $\approx 10.5\text{ ps}$. Mọi bus cân pha (DDR, MIPI, RGMII) phải cân bằng theo **thời gian trễ (`ps`)** và đồng nhất kiểu lớp trong cùng nhóm.

---

## 1. NHÓM `SCH` — Nguyên Lý, Chọn Linh Kiện & Ràng Buộc Trước Layout

### `SCH-01`: Kiến trúc phân cấp & Gán nhãn Net ngữ nghĩa
- Tách Schematic theo khối chức năng (Power/SMPS, MCU/SoC, Memory/DDR, Sensors/Analog, RF, External I/O).
- Đặt tên Net có quy tắc để tự động khớp 49 wildcard patterns trong `.kicad_pro`: `GND`, `POWER_RAIL`, `USBC_VBUS`, `SMPS_SW`, `SMPS_FB`, `IMP_50_SE`, `DIFF_90_USB`, `DIFF_90_USB3`, `DIFF_100_HS`, `MIPI_CSI`, `DDR_CLK`, `DDR_DQS`, `DDR_DQ_B0..B3`, `DDR_CMD`, `DDR_VREF`, `ETH_RGMII_TX/RX`, `ETH_MDI_100`, `CAN_DIFF_120`, `ESD_UNPROTECTED`, `ANALOG_HI_Z`.

### `SCH-02`: Trích xuất Rise Time từ IBIS/SPICE & Đánh giá Pinout IC
- Đọc datasheet hoặc tệp văn bản IBIS/SPICE (`dV/dt`, `Rise/Fall time`) của toàn bộ IC số chính để xác định $f_{\max}$ trước khi chọn stackup.
- Đánh giá mật độ chân Power/GND của IC/FPGA/BGA (nghiên cứu Howard Johnson: pinout nghèo chân GND làm xuyên âm tăng $5\times$).

### `SCH-03`: Tính toán PDN Target Impedance & Chống Anti-Resonance (`SCH-PDN-01..03`)
- Tính $Z_{\text{target}} = \Delta V_{\text{allow}} / \Delta I_{\text{max}}$ và điện dung tối thiểu cục bộ $C_{\min} = (I_{\text{surge}} \cdot \Delta t) / \Delta V_{\text{droop}}$.
- **Xóa bỏ "Huyền thoại 3 giá trị tụ" (`10nF` + `100nF` + `1uF` cùng vỏ):** Dùng **điện dung lớn nhất trong vỏ nhỏ nhất** (vd `1 uF–10 uF` vỏ `0402` hoặc `0.47 uF–1 uF` vỏ `0201`), chọn điện áp định mức **$\ge 2\times V_{\text{rail}}$** (tối thiểu $6.3\text{ V}$, X5R/X7R) để bù suy giảm DC Bias.
- **Flat Target Impedance (Steve Sandler):** Dập đỉnh cộng hưởng giữa tự cảm VRM/đường mạch $L_{\text{total}}$ và tụ MLCC bằng tầng tụ Bulk có ESR kiểm soát:
  $$C_{\text{damp}} = \frac{L_{\text{total}}}{Z_{\text{target}}^2}, \qquad \text{ESR}_{\text{damp}} \approx Z_{\text{target}}$$

### `SCH-04`: Cấm Ferrite Bead bừa bãi trên đường nguồn số (`SCH-PDN-04`)
- Không mắc nối tiếp Ferrite Bead trên rail `VCC`/`VDD` cấp cho MCU/FPGA có dòng chuyển mạch biến thiên (gây cộng hưởng LC kHz–MHz làm rung áp hàng trăm mV).
- Chỉ dùng Ferrite Bead cho nguồn Analog/PLL dòng nhỏ ổn định, kèm tụ dập có ESR đủ giữ $Q < 1$ (hoặc dự phòng vị trí $0\,\Omega$ để có thể nối tắt khi đo PDN).

### `SCH-05`: Giảm tốc sườn I/O, Lọc cổng ngoài & Nối giáp cáp $360^\circ$ (`SCH-EMC-01..03`)
- Gắn điện trở nối tiếp ($22\text{–}100\,\Omega$) hoặc mạch lọc RC/T-filter cho mọi đường GPIO/điều khiển đi ra đầu nối để làm tròn cạnh xung thừa băng thông.
- Mọi cặp vi sai đi ra cáp ngoài gắn **Common-Mode Choke** đặt sát đầu nối; dây đơn cực gắn bộ lọc thông thấp.
- **Áo giáp cáp (Cable Shield):** Kết nối **$360^\circ$ trực tiếp vào vỏ kim loại (Chassis)**; cấm nối vào mặt phẳng GND tín hiệu nội bộ.
- **Lỗ bắt vít (Mounting Holes):** Dự phòng bộ footprint song song (`0R` / tụ cao áp `1–10 nF` / trở dập `10–100R`) để tinh chỉnh tiếp địa đa điểm khi kiểm định EMC.

### `SCH-06`: Gán Footprint, MPN, DNP, Test Points & Fiducials
- 100% ký hiệu (trừ biểu tượng nguồn `#PWR`) phải có `Footprint`, `MPN`/`LCSC` và mô hình 3D STEP hợp lệ.
- Bố trí đủ **3 Global Fiducials** (`Exclude from BOM`) và `MountingHoles` ngay từ Schematic.
- Thêm `Test Points` cho các rail nguồn chính, SWD/JTAG, UART/I2C/SPI, Clock; bổ sung cặp pad đo PDN 2-Port Shunt-Through cho rail công suất quan trọng; gắn nhãn `DNP` rõ ràng cho linh kiện dự phòng.

### `SCH-07`: Bảo vệ Tĩnh điện ESD & Chọn Diode TVS (`SCH-ESD-01`)
- Chọn TVS theo đủ 6 tham số: (1) Chiều dẫn (`Uni` cho tín hiệu đơn cực, `Bi` cho lưỡng cực/CAN/nguồn có nguy cơ đảo cực); (2) $V_{\text{RWM}} \ge V_{\text{operating\_max}}$; (3) $V_C$ thấp nhất có thể ($\le$ TLP / `Abs Max` của IC); (4) Điện dung $C_j$: `< 0.5 pF` (USB 3.0, MIPI, 1G Eth, HDMI), `0.5–1.5 pF` (USB 2.0 HS), `> 1.5 pF` (DC/I2C/UART); (5) IEC 61000-4-2 tối thiểu Level 4 ($\pm 8\text{ kV}$ contact / $\pm 15\text{ kV}$ air); (6) Dùng **mảng TVS đóng gói chung (Matched Array)** cho cặp vi sai thay vì 2 diode rời.

### `SCH-08`: Quy tắc Nguyên lý BGA / FPGA (`SCH-BGA-01..04`)
- Xác nhận nhà máy lắp ráp hỗ trợ **X-Ray**, linh kiện `0201` và cỡ lỗ theo pitch BGA; luôn tham chiếu Reference Design của hãng (UG1099/UG483, ST/NXP AN).
- Thiết kế và ghi chú rõ **Power-On Sequencing** (`Core -> Transceiver -> Aux -> DDR/IO`) bằng chuỗi `PGOOD -> EN`.
- Thực hiện **Pin Swapping** trên FPGA/MCU để gỡ chéo dây trước layout; kiểm tra chân `NC` không nối khuôn trên BGA $0.5\text{ mm}$ (eMMC).

### `SCH-09`: Quy tắc Nguyên lý RAM DDR (`SCH-DDR-01..04`)
- Cho phép hoán đổi `DQ` **trong cùng 1 Byte Lane**; cấm đổi `DQS`, `DM/DBI`, `ADDR/CMD` hoặc đổi chéo giữa các Byte Lane.
- Chân `ZQ` nối trở $240\,\Omega \pm 1\%$ xuống GND sát chip; `VREF_CA/DQ` dùng cặp trở $1\%$ + tụ $100\text{ nF}$ sát chân IC.
- DDR3/DDR4 đa chip (Fly-by) gắn cụm trở đầu cuối `VTT` ($39\text{–}49.9\,\Omega \pm 1\%$) tại cuối tuyến + tụ $100\text{ nF}$ mỗi 2–4 trở. Trích xuất `Package/Die Delay` từ IBIS nhập vào thuộc tính pad.

### `SCH-10`: Quy tắc Nguyên lý Camera MIPI CSI-2 (`SCH-MIPI-01..03`)
- Dùng mảng TVS siêu thấp điện dung ($C_j \le 0.3\text{–}0.5\text{ pF}$) dạng **flow-through**.
- Cô lập nguồn cảm biến (`AVDD 2.8V`, `DVDD 1.2V`, `DOVDD 1.8V`) bằng LDO độ ồn thấp.

### `SCH-11`: Quy tắc Nguyên lý USB-C PD (`SCH-USB-01`)
- USB-C Sink $5\text{ V}/3\text{ A}$: bắt buộc dùng **2 điện trở $5.1\text{ k}\Omega \pm 1\%$ độc lập** kéo xuống GND cho `CC1` và `CC2` (cấm nối tắt hai chân dùng chung 1 trở).
- USB-PD ($100\text{ W}$ / $240\text{ W}$): dùng IC PD controller + cặp MOSFET P-channel đấu lưng-tựa-lưng (`back-to-back`) có giới hạn tốc độ sườn (slew-rate limiting) chống inrush current.

### `SCH-12`: Quy tắc Nguyên lý Gigabit Ethernet (`SCH-ETH-01`)
- Gắn điện trở **Series Termination** ($22\text{–}33\,\Omega$ đơn lẻ) sát đầu phát cho toàn bộ đường RGMII (`TX` sát MAC, `RX` sát PHY) và clock $25/125\text{ MHz}$.
- **Thứ tự chân Strapping bắt buộc:** `Chân PHY -> Điện trở Strapping -> Điện trở Series Termination -> Tuyến tới MAC`.
- Ưu tiên dùng **MagJack** (tích hợp biến áp + Bob Smith termination + tụ $1\text{ nF}/2\text{ kV}$); chân `RSET` dùng trở $1\%$ (vd $2.49\text{ k}\Omega$) sát PHY.

### `SCH-13`: Quy tắc Nguyên lý CAN / CAN-FD (`SCH-CAN-01..02`)
- Dùng **Split Termination**: 2 điện trở **$60.4\,\Omega$ (hoặc $60\,\Omega$) $\le 1\%$** cùng mã nối tiếp kèm tụ **$4.7\text{ nF}$** từ điểm giữa xuống GND (cắt common-mode tại $\approx 1.1\text{ MHz}$).
- Chọn Common-Mode Choke có đặc tuyến SRF phủ dải test EMC và được chứng nhận cân bằng chuyển đổi chế độ ($S_{CD21}/S_{DC21}$ / LCL). Mọi linh kiện trên `CANH` phải có bản sao giống hệt mã và dung sai trên `CANL`.

### `SCH-14`: Bắt buộc chạy ERC 0 Errors trước khi chuyển sang PCB
- Chạy `scripts/02_sch_erc_bom_audit.py --strict` đạt `total_errors == 0` và kiểm tra sơ bộ `docs/01_preliminary_bom.csv`.

### `SCH-15`: Quy tắc Độ dày Mạch cho Thiết kế $\ge 12$ lớp
- Không ép mặc định $1.6\text{ mm}$ ($62\text{ mil}$) cho mạch $12\text{–}16$ lớp nếu không bắt buộc cơ khí cắm rãnh card; tăng lên $1.9\text{–}2.0\text{ mm}$ ($75\text{–}80\text{ mil}$) để đảm bảo điện môi gia công an toàn.

---

## 2. NHÓM `PLACEMENT` — Stackup, Phân Vùng Không Gian & Đặt Linh Kiện

### `PLC-01`: Khởi tạo Board Setup, Gốc tọa độ & Đường viền `Edge.Cuts`
- Cấu hình Physical Stackup, Solder Mask (`expansion = 0 mm` hoặc `0.05 mm` cho BGA, `min web >= 0.075–0.125 mm`), bật **Tented Vias** và tích chọn **`Include stackup height in track length calculation`**.
- Đặt `Grid Origin` và `Drill/Place File Origin` tại góc dưới bên trái `(0, 0)`, trục Y tăng lên trên.
- Vẽ đường viền khép kín duy nhất trên `Edge.Cuts`, bo góc (`Fillet Lines` $2\text{–}4\text{ mm}$).

### `PLC-02`: Ma trận Stackup Chuẩn 2 / 4 / 6 / 8 Lớp (JLCPCB `3313` — $1.6\text{ mm}$)
**Quy tắc vàng (Rick Hartley & Phil's Lab):** (1) Mọi lớp `Signal` và `Power` phải sát ít nhất 1 lớp `GND` qua prepreg mỏng ($\approx 0.10\text{ mm}$); (2) Cấm đặt 2 lớp `Signal` kề nhau dùng chung một không gian điện môi; (3) Duy trì đối xứng đồng qua trục Z chống cong vênh reflow.

| Cấu hình | Thứ tự lớp (`L1` $\to$ `Ln`) | Thông số vật lý JLCPCB & Vai trò |
| :--- | :--- | :--- |
| **2 lớp** *(chỉ mạch đơn giản)* | `F.Cu (SIG+PWR)` / `B.Cu (Solid GND)` | FR-4 $1.6\text{ mm}$; mặt đáy giữ GND liền mạch tuyệt đối (chỉ nhảy cầu cực ngắn); không đổ đồng GND cắt vụn hai mặt. |
| **4 lớp (`JLC04161H-3313`)** | `L1: SIG+PWR` / `L2: GND` / `L3: GND` / `L4: SIG+PWR` | Prepreg `3313` $0.0994\text{ mm}$ ($\varepsilon_r = 4.05$), Core $1.265\text{ mm}$; dùng cho tải $\le 10\text{ A}$, 0 Via Stub khi chuyển `L1 <-> L4`. |
| **6 lớp (`JLC06161H-3313`)** | `L1: SIG` / `L2: GND` / `L3: SIG` / `L4: GND (hoặc PWR)` / `L5: GND` / `L6: SIG+PWR` | Đồng $1\text{ oz}/0.5\text{ oz}$, Prepreg $0.0994\text{ mm}$, Core $0.55\text{ mm}$; **miễn phí ENIG + Epoxy POFV**; min track/space $0.09\text{ mm}$, min drill $0.20\text{ mm}$. |
| **8 lớp (`JLC08161H-3313`)** | `L1: SIG` / `L2: GND1` / `L3: SIG (In2)` / `L4: GND2` / `L5: PWR (In4)` / `L6: SIG (In5)` / `L7: GND3` / `L8: SIG` | Đồng $1\text{ oz}/0.5\text{ oz}$, Prepreg $0.0994\text{ mm}$, Core $0.30/0.35/0.30\text{ mm}$; **miễn phí ENIG + Epoxy POFV**; `In2.Cu` kẹp 2 GND dành cho DDR/MIPI/Clock; `In5.Cu` tham chiếu `In4.Cu (PWR)` nên chỉ dùng cho DDR CMD/RGMII khi `In4.Cu` liền mạch cùng áp. |

### `PLC-03`: Neo cơ khí, Fiducials & Lỗ bắt vít
- Khóa trước toàn bộ đầu nối, lỗ bắt vít, nút nhấn, LED theo ràng buộc vỏ máy (ưu tiên gom đầu nối về 1–2 cạnh board).
- Đặt **3 Global Fiducials** ($1.0\text{ mm}$ pad / $2.0\text{ mm}$ mở mask) ở 3 góc xa nhất trên mỗi mặt có hàn SMD.

### `PLC-04`: Phân vùng Không gian $\ge 20H$ (Thay thế cắt mặt phẳng GND)
- Giữ **một mặt phẳng GND liền mạch duy nhất** (chỉ cân nhắc tách đất dưới $20\text{ kHz}$).
- Phân vùng vật lý riêng biệt: `Digital`, `Analog`, `RF`, `SMPS` và từng mức điện áp; tách khối Analog và khối Digital tối thiểu **$20 \times H$** (và tách cuộn cảm SMPS khỏi thạch anh/RF/Analog tối thiểu **$10\text{–}15\text{ mm}$**).
- Đặt các IC giao tiếp I/O và bộ lọc cổng sát ngay đầu nối ra cáp ngoài.

### `PLC-05`: Đặt Tụ Decoupling & Kiểm soát Tự cảm Vòng lặp (`PLC-PDN-01..03`)
- Với QFP/QFN/SOIC: đặt tụ lọc **cùng mặt trên (`F.Cu`)** cách pad `VDD`/`GND` **$\le 2.0\text{ mm}$** (tránh thả via xuống đáy thêm $1.5\text{–}2.0\text{ nH}$).
- Kéo cặp via `PWR`–`GND` của tụ sát nhau tối đa; tỏa đều tụ sát từng cụm chân nguồn thay vì gom thành hàng dài một phía.

### `PLC-06`: Sắp xếp Khối Nguồn Xung SMPS (Buck & Boost)
- Đặt **100% linh kiện công suất trên cùng 1 mặt (`F.Cu`)** ngay phía trên mặt phẳng GND liền mạch: $C_{\text{in}}$, IC, $L$, $D$, $C_{\text{out}}$, tụ bootstrap.
- Thu gọn cực tiểu vòng lặp nóng (`Buck`: $C_{\text{in}} \to Q_{\text{HS}} \to D/Q_{\text{LS}} \to \text{GND}$; `Boost`: $Q_{\text{SW}} \to D \to C_{\text{out}} \to \text{GND}$).
- Đặt cầu chia áp hồi tiếp `FB` sát chân `FB` của IC, xoay xa khỏi cuộn cảm $L$; nếu có nhiều cuộn cảm không bọc từ gần nhau, xoay **vuông góc $90^\circ$** chống hỗ cảm.

### `PLC-07`: Pad BGA (NSMD vs SMD), Hành lang Tụ Mặt đáy & PDN 4 Tầng (`PLC-BGA-01..04`)
- Ưu tiên pad **NSMD** (hoặc **SMD** nếu datasheet yêu cầu); giữ **Solder Mask Sliver $\ge 0.075\text{ mm}$** (khuyến nghị $0.10\text{ mm}$).
- Triển khai PDN 4 tầng cho BGA/FPGA: (1) Cặp mặt phẳng `PWR`–`GND` mỏng; (2) Tụ `0201` đặt mặt đáy `B.Cu` kẹp giữa cặp via `PWR`–`GND`; (3) Tụ `0402`/`0603` trong hành lang chữ thập mặt đáy; (4) Tụ Bulk `1206` quanh chu vi BGA.
- Vẽ khung Silkscreen Bounding Box và dấu chỉ chân `A1`; vẽ vùng `Rule Area` mang tên **`BGA_FANOUT`** bao quanh BGA mở rộng $1.0\text{ mm}$.

### `PLC-08`: Sắp xếp RAM DDR & Camera MIPI CSI-2
- **DDR:** Đặt DRAM cách SoC $10\text{–}25\text{ mm}$; với nhiều chip DRAM, xếp thẳng hàng tuyến tính `SoC -> DRAM 0 -> DRAM 1 -> Cụm trở VTT` (cách chip cuối $5\text{–}10\text{ mm}$).
- **MIPI CSI-2:** Đặt đầu nối FPC sát ngân hàng chân MIPI tránh đảo cặp, mảng ESD flow-through cách đầu nối $2\text{–}5\text{ mm}$.

### `PLC-09`: Trình tự Bảo vệ ESD & Đối xứng Gương Cổng I/O (`PLC-ESD-01`, `PLC-CAN-01`)
- Xếp thẳng hàng không ngoại lệ từ mép mạch vào: **`Connector -> TVS Diode -> Chống ngược cực / CMC / Filter -> IC`**.
- **CAN / CAN-FD:** `CANH` và `CANL` bắt buộc dùng 2 chân đầu nối liền kề tương đương nhau; xếp chuỗi `TVS -> CMC -> Split Termination` thành **hình ảnh đối xứng gương tuyệt đối**.

### `PLC-10`: Sắp xếp USB-C PD & Ethernet (`PLC-USB-01`, `PLC-ETH-01`)
- **USB-C PD:** Đặt tụ lọc đầu vào và cặp MOSFET back-to-back sát cổng USB-C; vẽ vùng `Rule Area` mang tên **`USBC_CONN_NECK`** quanh chân VBUS đầu nối; nối điện trở shunt đo dòng bằng cặp sense **Kelvin 4 dây**.
- **Ethernet:** Giữ `MAC <-> PHY` $\le 30\text{–}50\text{ mm}$ và `PHY` sát `MagJack`. Với MagJack, chạy mặt phẳng Digital GND liền mạch tới sát đầu nối; với biến áp rời cách ly $1.5\text{–}2.25\text{ kV}$, mở khe Keepout không đồng trên tất cả các lớp ngay giữa thân biến áp.

### `PLC-11`: Tiếp địa Tản nhiệt & Lồng chắn Board-Level Shield (`PLC-EMC-01..04`)
- Cấm thả nổi tản nhiệt kim loại trên chip tốc độ cao: đóng nắp chắn trước khi dán tản nhiệt, hoặc tiếp địa tản nhiệt tại $\ge 4$ góc (khuyến nghị 8–16 điểm bằng spring fingers / cầu dập cộng hưởng).
- Khoảng cách giữa các điểm tiếp địa vỏ máy hoặc chân hàn nắp chắn $\le \lambda/10$ ngoài không khí và hàng via trong FR-4 **$\le \lambda/20$** (do vận tốc sóng giảm một nửa trong FR-4).
- Mọi dây xuyên tường chắn phải đi qua bộ lọc ngay tại ranh giới tường chắn hoặc chạy ngầm Stripline; cổng kim loại ép kín vào mặt máy bằng gioăng dẫn điện $360^\circ$.

### `PLC-12`: Vùng cấm Đồng (Keepout / Rule Areas)
- Dùng `Draw Rule Areas` cấm đổ đồng/đi dây/via dưới ăng-ten RF, dưới cuộn cảm công suất lớn, khe cách ly rơ-le/cao áp và quanh tuyến RF trên `F.Cu` (nếu không thiết kế CPWG).

### `PLC-13`: Cổng Kiểm Định Placement Bắt Buộc
- Chạy `scripts/03_placement_audit.py --strict` đạt 0 lỗi và duyệt trực quan bằng `3D Viewer` (`Alt+3`) trước khi kéo bất kỳ đường dây nào.

---

## 3. NHÓM `ROUTING` — Trở Kháng, Via, DDR/MIPI, BGA, EMC & Sign-Off

### `RTG-01`: Thứ tự Ưu tiên Định tuyến Bắt buộc
1. Fanout 100% BGA (xem `RTG-07`).
2. RF / Thạch anh HSE-LSE / Xung nhịp chính.
3. RAM DDR & Camera MIPI CSI-2.
4. Cổng tốc độ cao (USB-C/USB 3.x, Gigabit Ethernet RGMII/MDI, CAN-FD).
5. Tín hiệu Analog trở kháng cao (ADC, cảm biến).
6. Vòng lặp nóng SMPS & Mạng cấp nguồn Power Rails.
7. Tín hiệu Digital tốc độ thấp (`GPIO`, `UART`, `I2C`, `EN`, `BOOT0`).

### `RTG-02`: Mặt phẳng Tham chiếu, Khe cắt & Cấm Đảo đồng Trôi nổi (`RTG-RH-01..10`)
- **Cấm tuyệt đối đi dây vắt qua khe cắt trên GND Plane** (tăng EMI $20\text{–}30\text{ dB}$).
- **Cấm vắt dây qua khe Power Plane** khi điện môi tới GND dày $> 0.20\text{ mm}$ ($8\text{ mil}$, tăng EMI $20\text{–}40\text{ dB}$). Chỉ được tham chiếu vào Power Plane khi đó là đúng mức áp sinh ra tín hiệu và liền mạch.
- Để chặn nhiễu nguồn, **chỉ cắt Power Plane, giữ nguyên GND Plane liền mạch**.
- Loại bỏ hoàn toàn đảo đồng trôi nổi (floating copper); trên mạch 2 lớp không có mặt phẳng liền mạch, chạy dây GND song song (**coplanar ground / triplets**) nối mass **ở cả hai đầu**; không dùng `Copper Pour` tràn lan thay mặt phẳng GND trên mạch 2 lớp (gây tăng bức xạ trường gần $20\times$).
- Bỏ "luật 20H mép mạch" (không lùi Power Plane vào $20H$ khỏi mép GND).

### `RTG-03`: Quy tắc 3H Chống Xuyên âm & Bảng Trở kháng `JLC06161H / JLC08161H-3313`
- Rẽ quạt giãn rộng ngay khi thoát khỏi pad IC; giữ khoảng cách cạnh-tới-cạnh **$\ge 3H$** ($H = 0.0994\text{ mm} \implies \ge 0.30\text{–}0.35\text{ mm}$).
- Độ rộng dây trở kháng kiểm soát chuẩn JLCPCB `3313` ($1\text{ oz}$ ngoài / $0.5\text{ oz}$ trong):

| Stackup & Lớp KiCad | $50\,\Omega$ SE ($W$) | $90\,\Omega$ Diff ($W/S$) | $100\,\Omega$ Diff ($W/S$) | $120\,\Omega$ CAN ($W/S$) |
| :--- | :---: | :---: | :---: | :---: |
| **4L / 6L / 8L — `F.Cu`, `B.Cu`** | $0.165\text{ mm}$ | $0.145 / 0.127\text{ mm}$ | $0.120 / 0.150\text{ mm}$ | $0.100 / 0.200\text{ mm}$ |
| **6L — `In2.Cu` (Stripline)** | $0.130\text{ mm}$ | $0.115 / 0.127\text{ mm}$ | $0.100 / 0.150\text{ mm}$ | — |
| **8L — `In2.Cu`, `In5.Cu` (Stripline)** | $0.115\text{ mm}$ | $0.100 / 0.127\text{ mm}$ | $0.090 / 0.165\text{ mm}$ | — |

*(DDR4/LPDDR4 yêu cầu $40\,\Omega$ SE / $80\,\Omega$ DP trên 8L: lớp ngoài $0.240\text{ mm}$ / $0.175/0.127\text{ mm}$; lớp trong $0.175\text{ mm}$ / $0.125/0.127\text{ mm}$.)*

### `RTG-04`: Kích thước Via, Annular Ring Bù mạ & Khả năng Chịu dòng
- Công thức Annular Ring thực tế (bù lỗ khoan mạ $+0.10\text{ mm}$): $\text{OAR} = \frac{D_{\text{pad}} - (D_{\text{hole}} + 0.10)}{2} \ge 0.15\text{ mm}$ (mạch 4L), hoặc $\ge 0.125\text{ mm}$ hình học (mạch 6/8L JLCPCB với via $0.45/0.20\text{ mm}$).
- Khai thác độ chính xác LDI cho BGA chặt: lớp ngoài `Annular Ring >= 0.075 mm`, lớp trong `>= 0.100 mm`.
- Via chuẩn tải $1\text{–}2\text{ A}$: ghép song song $N_{\text{via}} = \lceil I_{\max} / 1.0\text{ A} \rceil$.
- Cấm Via-in-Pad trên SMD thường (gây hút thiếc) trừ khi dùng **POFV**; với **QFN Thermal Pad**, xếp via ($\le 0.30\text{ mm}$) so le theo **chu vi pad** và để trống vùng giữa giữ kem hàn.

### `RTG-05`: Chống Via Wall, Transfer Via & Lưới Stitching Via $\lambda/6$
- **1 Via GND riêng/pad** cho mọi tụ lọc/chân GND (cấm nối tiếp nhiều tụ vào 1 via).
- **Cấm Via Wall:** Xếp so le các via khác GND với tâm cách nhau **$\ge 0.65\text{ mm}$** (ngoài vùng `BGA_FANOUT`) và chạy **`Tools -> Remove Unused Pads`** để đồng GND luôn len lỏi liền mạch.
- **GND Transfer Via:** Chuyển `L1 <-> L3` qua cùng 1 lớp `L2 GND` không cần Return Via; mọi chuyển lớp giữa **2 mặt phẳng GND khác nhau** bắt buộc đặt $\ge 1$ GND Transfer Via sát cạnh ($\le 1.50\text{ mm}$; cặp vi sai đặt 2 GND Via đối xứng hai bên; RF/Analog nhạy đặt 4 GND Via bao quanh).
- **Chống Cộng hưởng Hốc Mặt phẳng (Bogatin & Smith):** Khâu lưới GND Stitching Via toàn mạch với bước $d \le \frac{c}{6 \cdot f_{\max} \cdot \sqrt{\varepsilon_r}}$ (và $\le \lambda/20 \approx 3\text{ mm}$ quanh đường RF $2.4\text{ GHz}$).

### `RTG-06`: Định tuyến Nguồn (Routed Power vs Plane) & Mạch SMPS (`RTG-PDN-01`)
- Tổng dòng hệ thống $\le 10\text{ A}$: ưu tiên giữ 2 lớp GND và đi dây nguồn rộng (`0.5 mm` tải $3\text{ A}$, `2.5 mm` tải $10\text{ A}$ lớp ngoài $1\text{ oz}$); dòng hàng chục Ampe hoặc BGA đa rail dùng Power Plane ép sát GND ($\le 0.10\text{ mm}$).
- **SMPS:** Đi nút `SW`/`LX` ngắn nhất và **rộng vừa đủ chịu dòng** (cấm phình to tạo tụ ký sinh xuống GND); ép dòng vào qua pad $C_{\text{in}}$ trước, trích tải và đường hồi tiếp `FB` từ **sau pad $C_{\text{out}}$ cuối cùng**; đi dây `FB` mảnh ($0.18\text{ mm}$) vòng tránh xa cuộn cảm $L$ và nút `SW`; bật Thermal Relief cho tụ/trở `0402` chống tombstoning.

### `RTG-07`: Chiến lược Fanout BGA 8 Bước & Luật HDI Microvia (`RTG-BGA-01..07`)
- **Bước chân (Pitch):** $\ge 0.80\text{ mm}$ dùng Dog-bone $45^\circ$ chia 4 góc phần tư (tạo hành lang chữ thập giữa đáy đặt tụ); $0.65\text{ mm}$ dùng Dog-bone tinh (`0.35/0.40 mm`) hoặc POFV; $\le 0.50\text{ mm}$ dùng **Epoxy POFV Via-in-Pad** (miễn phí trên JLCPCB $\ge 6$L) hoặc **HDI Microvia**.
- **HDI Microvia:** Aspect Ratio $H/D \le 0.75:1$ (lỗ $0.10\text{ mm}$ cần prepreg $\le 0.075\text{ mm}$). **CẤM xếp chồng (Stacked/Towered) Microvia lên Buried Via** — bắt buộc **xếp so le (Staggered)** để chống nứt nhiệt **Eyebrow Crack** (đặc biệt trên thiết bị bay UAV chịu sốc nhiệt).
- **Kiểu lấp Via-in-Pad (IPC-4761):** Cấm Solder Mask Plugging (lấp 60% gây nổ khí reflow); dùng Epoxy POFV (Type VII) hoặc Copper Fill (nếu cần tách mã khoan, đặt đường kính lỗ lệch $0.001\text{ mm}$ như $0.201\text{ mm}$). Nếu tận dụng via BGA làm Test Point: bắt buộc `Top Tented` và chỉ mở mặt đáy (`Bottom Untented`).
- **Quy trình 8 bước bắt buộc:** (1) Khóa khối quanh BGA + pin-swap $\to$ (2) Đặt 100% tụ đáy BGA $\to$ (3) Fanout PWR/GND ghép đôi cặp via $\to$ (4) Lập sơ đồ phân lớp $\to$ (5) Kéo 2 hàng ngoài cùng xa mép BGA $\to$ (6) Đặt 100% Via cho toàn bộ BGA $\to$ (7) Kéo đoạn thoát ngắn (escape stubs) $\to$ (8) Xác nhận **0 chân BGA bỏ quên** trước khi đi dây tổng thể.

### `RTG-08`: Định tuyến RAM DDR (Fly-by, Byte Lane & Length Matching)
- **Đồng nhất lớp theo Byte Lane:** Mỗi Byte Lane (`DQ[0:7]`, `DM/DBI`, `DQS_P/N`) đi trọn vẹn trên cùng kiểu lớp (vd `Byte 0 & 2` trên `In2.Cu`; `Byte 1 & 3` trên `F.Cu`/`B.Cu`) và cùng số via.
- **Fly-by `CLK/ADDR/CMD/CTRL`:** Đi chuỗi nối tiếp `SoC -> DRAM 0 -> DRAM 1 -> VTT`, nhánh rẽ stub vào bi BGA $\le 1.5\text{–}2.0\text{ mm}$; che chắn `CK_P/N` trên `In2.Cu` cách tối thiểu $4H$ ($\ge 0.40\text{ mm}$).
- **Giãn cách:** Nội bộ Byte Lane $\ge 2.5H\text{–}3H$ ($0.25\text{–}0.30\text{ mm}$); giữa các Byte Lane hoặc với `CMD` $\ge 3.5H\text{–}4H$ ($0.35\text{–}0.40\text{ mm}$).
- **Meander & Dung sai (đã cộng Package Delay):** Khe răng cưa meander $\ge 3W\text{–}4W$, góc $45^\circ$/bo cung.
  - `CK P/N`, `DQS P/N` intra-pair: $\le \pm 0.125\text{ mm}$ ($\le 1\text{ ps}$).
  - `DQ/DM` so với `DQS` cùng Byte Lane: **DDR3 $\le \pm 0.50\text{ mm}$ ($\pm 3.5\text{ ps}$)**; **DDR4/LPDDR4 $\le \pm 0.25\text{ mm}$ ($\pm 1.75\text{ ps}$)**.
  - `ADDR/CMD` so với `CK`: DDR3 $\le \pm 2.5\text{ mm}$; DDR4 $\le \pm 1.0\text{–}1.25\text{ mm}$ (LPDDR4 >3200 MT/s: $\pm 0.50\text{ mm}$). Giữ $L_{\text{DQS}} \le L_{\text{CK}}$ cho Write Leveling.

### `RTG-09`: Định tuyến Camera MIPI CSI-2 (D-PHY v1.2 / v2.1)
- Trở kháng **$100\,\Omega \pm 10\%$ Diff**; đi trọn vẹn trên **`F.Cu` (0 via)** hoặc **`In2.Cu` (Dual-GND Stripline)**; **cấm đi trên `In5.Cu` (tham chiếu PWR)**.
- Tối đa **2 via/đường** đặt ngang hàng đối xứng kèm 2 GND Transfer Via; tổng đoạn tách cặp (uncoupled length) $\le 2.5\text{ mm}$; giãn cách giữa các lane $\ge 4H$ ($0.40\text{ mm}$), cách nguồn nhiễu ngoài $\ge 5H$ ($0.50\text{ mm}$).
- **Dung sai Skew:**
  - `1.5 Gbps/lane` (v1.2): Intra-pair $\le 0.15\text{ mm}$ (mục tiêu $0.10\text{ mm}$), Inter-pair $\le 1.0\text{–}1.5\text{ mm}$ ($\le 7\text{ ps}$), dài PCB $\le 100\text{–}120\text{ mm}$.
  - `2.5 Gbps/lane` (v2.1): Intra-pair $\le 0.10\text{ mm}$, Inter-pair $\le 0.50\text{ mm}$ ($\le 3.5\text{ ps}$), dài PCB $\le 80\text{–}100\text{ mm}$, tránh via stub (ưu tiên 0 via trên `F.Cu`).

### `RTG-10`: Định tuyến USB-C, Gigabit Ethernet & CAN-FD
- **USB-C PD & USB 2.0/3.x:** `VBUS` $5\text{ A}$ rộng $\ge 2.8\text{ mm}$ (khuyến nghị $3.5\text{–}4.1\text{ mm}$). Cặp vi sai **$90\,\Omega$**, dài $\le 8\text{ inch}$ ($200\text{ mm}$); intra-pair skew USB 2.0 HS $\le 150\text{ mil}$ (siết $\le 1.0\text{ mm}$), USB 3.x $\le 5\text{ mil}$ ($0.125\text{ mm}$ + bù bond-wire); USB 3.x được phép đảo cực `P <-> N` và không cần cân `SSTX` với `SSRX`.
- **Gigabit Ethernet:** RGMII $50\,\Omega$ SE ưu tiên đi lớp Stripline sâu (giảm via stub), cân trễ riêng nhóm `TX` và `RX` ($\le 50\text{–}100\text{ ps}$ gồm Package Delay). MDI 4 cặp vi sai $100\,\Omega$, siêu ngắn, intra-pair $\le 0.15\text{ mm}$.
- **CAN / CAN-FD:** Cặp vi sai $120\,\Omega$, intra-pair $\le 0.25\text{ mm}$, giữ **đối xứng môi trường mặt cắt ngang tuyệt đối** (khoảng cách bằng nhau ở cả hai phía tới đồng đổ, via fence và mép mặt phẳng $\ge 0.50\text{ mm}$) để triệt tiêu chuyển đổi chế độ ($S_{CD21}/S_{DC21}$).

### `RTG-11`: Định tuyến Bảo vệ ESD (`RTG-ESD-01`)
- Đi xuyên thẳng (**flow-through**, 0 stub) qua pad mảng TVS; xả chân mass TVS bằng dây rộng ngắn kèm $\ge 2$ GND Via sát chân.
- **Cấm** chạy dây đã bảo vệ (sau TVS) song song hoặc chồng lớp với dây chưa bảo vệ (trước TVS), giữ cách ly $\ge 0.60\text{ mm}$.

### `RTG-12`: Vòng Bảo vệ Mép mạch (EMC Pullback & Perimeter Guard Ring)
- Kéo lùi mọi đường tín hiệu tốc độ cao vào trong cách `Edge.Cuts` tối thiểu **$1.50\text{ mm}$** (đồng thường $\ge 0.50\text{ mm}$).
- Chạy vòng đồng GND (`Perimeter Guard Ring`) bao quanh mép `F.Cu` và `B.Cu`, khâu chặt xuống các lớp GND bằng hàng via cách nhau $\le \lambda/20$ (hoặc dùng Edge Plating).

### `RTG-13`: Chống Ghép ngang (Broadside Coupling) & Cân bằng Đồng
- Nếu bắt buộc có 2 lớp Signal kề nhau, đi vuông góc tuyệt đối (X–Y).
- Nếu đổ đồng GND lớp ngoài (`F.Cu`) để cân bằng đồng, giữ khe cách ly tới đường RF/High-Speed $\ge 3H$ ($0.35\text{ mm}$) và xóa sạch đảo đồng cô lập.

### `RTG-14`: Tối ưu Cuối cùng Trước khi Chạy Audit
- Chạy `Tools -> Remove Unused Pads` (giữ lớp ngoài), sau đó `Refill All Zones` (`B`).
- Căn chỉnh gọn Silkscreen (chiều cao $\ge 1.0\text{ mm}$, dày $\ge 0.15\text{ mm}$, không đè pad/lỗ, đủ ký hiệu Pin 1 / cực tính).

### `RTG-15`: Cổng Kiểm Định Tự Động & Xuất Hồ sơ Sản xuất (Sign-Off Gate)
- Chạy `scripts/04_routing_audit.py --strict` đạt **0 Errors** (`kicad-cli pcb drc` + toàn bộ kiểm định v4.1).
- Chạy `scripts/05_export_manufacturing.py` để xuất trọn gói Gerber + PTH/NPTH Drill + `impedance_control.txt` ZIP + JLCPCB CPL CSV + Assembly PDFs + 3D STEP + `05_release_manifest.json`.


---

## 4. Phần Bổ Sung Chuyên Biệt Cho KiCad 10 (`K10-01` đến `K10-06`)

Khi chạy trên **KiCad 10.x** (từ 10.0.0 trở lên), AI Agent khai thác thêm 6 năng lực gốc sau để giảm lỗi và tăng độ chính xác SI/PI:

- **`K10-01` — Time-Domain Track Tuning (Cân chiều dài theo miền thời gian `ps`):** Bật tùy chọn **`Enable time domain tuning`** trong trình cân chiều dài của KiCad 10 cho các bus **DDR3/DDR4/LPDDR4**, **MIPI CSI-2** và **RGMII** thay vì chỉ nhìn milimét hình học. Đảm bảo đã khai báo đủ hằng số điện môi $\varepsilon_r$ trong `Physical Stackup` để KiCad 10 tự tính chính xác chênh lệch Microstrip so với Stripline và độ trễ via.
- **`K10-02` — Design Variants (Biến thể lắp ráp chuẩn hóa):** Thay cho việc gõ thủ công chuỗi `"DNP"` vào trường `Value`, sử dụng tính năng **Design Variants** gốc của KiCad 10 để quản lý các biến thể cấu hình (ví dụ bản có/không có đầu cuối `VTT`, bản thay đổi cấu hình nguồn/cảm biến) và truyền `--variant <name>` vào `kicad-cli` ở Stage 1 và Stage 4.
- **`K10-03` — Unconstrained Pin/Gate Swap & Back-Annotation:** Trong quá trình thoát chân **BGA / FPGA** hoặc gỡ chéo dây **DDR Byte Lane**, tận dụng tính năng hoán đổi chân trực tiếp trên PCB Editor của KiCad 10 và đồng bộ ngược (back-annotate) về Schematic mà không phải sửa tay netlist.
- **`K10-04` — PCB Design Blocks & Thứ tự Ưu tiên Zone (Zone Ordering):** Đóng gói các khối nguồn xung **SMPS (Buck/Boost)**, cổng **USB-C PD** và chuỗi lọc **RF** đã qua kiểm định thành **PCB Design Blocks** để tái sử dụng nguyên cụm placement + routing. Lưu ý trong KiCad 10, độ ưu tiên đổ đồng của Zone được xác định theo **thứ tự tương đối giữa các Zone** (Zone ordering).
- **`K10-05` — Component Classes & Graphical DRC Rule Editor:** KiCad 10 cung cấp trình soạn thảo luật DRC đồ họa cho `.kicad_dru` và hỗ trợ điều kiện **`Component_Class`** (ví dụ `B.Component_Class == 'BGA'` hoặc `'HV'`), giúp AI Agent bổ sung luật cách ly điện áp cao/BGA theo lớp linh kiện song song với `Rule Area`.
- **`K10-06` — IPC API (`kicad-python` / `kipy`) & Headless `sexpr`:** Do SWIG `pcbnew` đã chính thức bị đánh dấu lỗi thời (dự kiến gỡ bỏ ở KiCad 11), AI Agent ưu tiên dùng `--backend ipc` khi làm việc trực tiếp với phiên KiCad 10 đang mở (`Preferences -> Plugins -> Enable KiCad API`, cài `pip install kicad-python`), hoặc `--backend sexpr` / `auto` khi chạy hoàn toàn không giao diện (headless CI).
