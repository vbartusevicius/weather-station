# weather-station v1 — function-tracing audit (audit 2)

Scope: release hardware/releases/v1 (panel = main+crown+dome+probe+power+rain_ring + dome_legacy).
Pad nets extracted directly from the released .kicad_pcb files (net dump per refdes).

## Verified loops / pin maps (datasheet + board nets)
- UCC27524ADR (crown U2-U5, SOIC-8, TI SLUSBA7B p1: "Wide VDD range 10V-35V", "TTL and CMOS compatible input
  logic threshold (independent of supply voltage)", "Output held low ... during VDD UVLO"): board pins
  1/8=XD_EN_x(EN), 2=TX_P(INA),4=TX_N(INB),5=OUT_B,7=OUT_A,6=VDRV(+12V_HEAT via R17 10R),3=GND. EN has 2k2
  pull-down (R13-16) -> outputs LOW while STM32 unprogrammed. TX_P=PC6=TIM8_CH1, TX_N=PC10=TIM8_CH1N
  (DS12589 LQFP64 pin 38/52 verified vs ST table). Drives transducer differentially at 12 V (< 150 Vp-p max).
- STM32G431RBT6 LQFP64 map verified vs DS12589 Fig.10: 13=PA1(OPAMP1_VINP),17=PA3(VINM0),18=PA4(ADC2_IN17),
  22=PC4(I2C2_SCL),42=PA8(I2C2_SDA),44=PA10,49=PA13(SWDIO),50=PA14(SWCLK),56-58=PB3/PB4/PB5(SPI1 SCK/MISO/MOSI),
  59/60=PB6/PB7(MUX_S0/S1),61=PB8-BOOT0,62=PB9(AS_IRQ). Firmware crown/src/main.cpp uses
  OPAMP_PGA_CONNECT_INVERTINGINPUT_IO0_BIAS (PA3=VREF) — legitimate G4 PGA-bias mode; matches board.
- AN2606 p280 Table 116 (STM32G431/441): ROM bootloader I2C2 on PC4(SCL)/PA8(SDA), 7-bit addr 0b1010100=0x54;
  USART1 PA9/PA10; SPI2 NSS=PB12. Cable brings I2C_SDA/SCL to these pins -> first flash over I2C possible;
  CROWN_BOOT0 on main XIAO pin3 (GPIO2 per docs), CROWN_NRST on pin11 (GPIO18). R28 10k pull-up on PA10
  (USART1_RX idle high); BL_PB12 net actually lands on pin33=PB11 (net-name mismatch only).
- J12 TC2030-CTX: pad order 1=VCC,2=SWDIO,3=nRESET,4=SWCLK,5=GND (tag-connect.com TC2030-CTX_1.pdf) matches
  board pads 1=+3V3,2=SWDIO,3=CROWN_NRST,4=SWCLK,5=GND.
- Transducer CUSA-TR65-065-2200-TH68 (Same Sky DS): 40 kHz, C=2200pF typ, echo sensitivity 120 mV @1m,
  SPL 100 dB @10V/30cm, Z~3k, 150Vp-p max. At 12 V drive, ~101.6 dB@30cm -> ~116 dB at the 55 mm opposing
  face (~13 Pa); est. received 10-50 mV (est.), x0.955 x~7.5 preamp -> ~75-375 mV into PGA x2..32 -> fits
  ADC with gain margin; saturation avoidable via PGA gain select.
- "47k+10n tap" REAL: transducer pin A -> R5-8 47k -> C30-33 10n -> XD_x_RX -> R9-12 1M -> US_VREF.
  At 40 kHz |Xc10n|=398R: H=1M/(1M+47k-j398)~0.955. During TX the HC4052 pin sees the AC swing clamped by
  its ESD diodes at ~+-0.2 mA through 47k (RISK: input abs-max exceeded during TX bursts; low energy).
- HC4052 (crown U7): VCC=+3V3 (allowed 2-6V); signals biased 1.65 V; S0/S1=PB6/PB7. TI/Nexperia PDF not
  retrievable in sandbox -> datasheet value UNVERIFIED, pin map vs 74HC4052 standard consistent.
- TLV9062IDR (TI): "Unity-gain bandwidth: 10MHz" (p1). Stage gain = 1+R21(6k8)/R20(1k)~7.8, C20 220p pole
  ~106 kHz -> closed-loop BW fine at 40 kHz. Second half = piezo charge amp: Cf=22n,Rf=4M7 -> 1.5 Hz HP.
- BMP585 (probe U5, Bosch DS003/flyer pin table): 1=SCL,2=SDA,3=SDO->VDDIO (addr 0x47),4=VDDIO,5=INT NC,
  6=GND,7=CSB->VDDIO (I2C mode),8=VDD,9=L/M NC — board matches exactly.
- SCD41 (probe U1, Sensirion DS Table 6): 6=GND,7=VDD,9=SCL,10=SDA,19=VDDH,20/21=GND — board matches;
  VDDH=VDD=+3V3_PROBE (AP2112K-3.3, Diodes DS39724 "600mA CMOS LDO") — peaks (~60-100 mA est.) << 600 mA.
- SP3485 (main U7): 1=RO->RS485_RX,2=/RE->DE,3=DE,4=DI->TX,5=GND,6=A,7=B,8=+3V3 — standard pinout.
  Failsafe R9 390R A->3V3, R10 390R B->GND, R26 120R A-B: V_AB~0.44 V > 0.2 V failsafe margin; ~3.7 mA.
- PMSA003I (Plantower manual V2.6): pins 1/2 VCC 5V,3/4 GND,5 RESET(int pull-up),6/8 NC,7 SCL,9 SDA,
  10 SET(int pull-up). Harness wires 1->+5V,3->GND,7->SCL,9->SDA, 5/10 open — correct; I2C 3.3V compatible.
- MMC5983MA (crown U6, MEMSIC RevA): 1=SCL,2=VDD,4=CS->VDDIO(I2C),10=CAP(MAG_CAP),13=VDDIO,15=INT NC,
  16=SDA — board matches; I2C addr 0x30.
- AS3935-BQFT (crown U9, ScioSense DS Fig.3/4): 1=ACG(+C26),2=INN(GND),3=INP(AS_INP w/ C27/C28 470p+R26),
  4=GND,5=VDD,6=VREG->+3V3,7=EN_VREG->GND,8=CS,9=SI->GND(SPI mode),10=IRQ,11=SCK,12=MISO,13=MOSI,17 EP=GND
  — board matches; MA5532-AE 100 uH antenna hand-fit.
- LM2903 (probe U4): out1=CO2_GATE(open-collector, R6 10k pull-up to 3V3_PROBE), IN-=VSET(2.72V), IN+=NTC,
  R7 470k hysteresis, VCC=+12V_HEAT — thermostat drives AO3400A gate (1=G,2=S->CO2_HEAT_RTN,3=D->heater).
  Heater: +12V -> R1+R2 680R//680R=340R -> Q1 -> CO2_HEAT_RTN -> main R17 1R shunt -> GND; P=144/340=0.42W.
- Power: TPS54360 (TI SLVSBB4G p5: VIN abs max 65 V): FB 27k/5k1 -> 5.04V; RT 150k -> ~610kHz.
  MT3608: FB 130k/6k8 -> 12.07V boost; F1 0.75A PTC on output. AP2112K-3.3 EN tied to +5V.
- I2C map: PMSA003I 0x12, TSL25911 0x29, crown 0x2A (bootloader 0x54), MMC5983 0x30, SHT40 0x44,
  BMP585 0x47, ADS1115 main 0x48 (ADDR=GND), ADS1115 dome 0x49 (ADDR=VDD), SGP41 0x59, SCD41 0x62,
  LSM6DS3 0x6A (CS=+3V3,SDO=GND) — no conflicts. Pull-ups 2k2 on main only; ~400 mm total bus @100 kHz OK.
- JST-SH cables: BOM = housings + loose SSH-003T-P0.2 contacts, builder crimps pin1<->pin1 (docs state it
  explicitly); connector pin maps identical both ends (J2<->J1 12p, J3<->J1 10p, J5<->J1 10p, J6<->J1 2p).
- XIAO 5V: D5 SS14 conducts board +5V -> +5V_XIAO; USB feed cannot back-drive board 5V rail (isolated).
- XIAO-C6 map plausible: pin5=SDA(D4/GPIO22),6=SCL(D5/GPIO23),7/8=UART TX/RX (GPIO16/17) for RS-485.
- Dome TIA: PD pad1=anode at UV_VB(3.23V via 100k/4M7), cathode pad2=UVx_IN=op-amp in- (virtual 3.23V):
  zero-bias photovoltaic; photocurrent -> output swings DOWN from 3.23V to ADS1115 (large range).
  Relies on Genicom pad1=anode (assembly doc states pad1=anode) — polarity-mark check on first article.

## Findings
- F1 DEGRADED: TPS54360 EN pin (power U1 p3) divider R1 470k/R2 100k -> V_EN=VIN*0.175. At SMAJ36A clamp
  (~58 V) V_EN~10.2 V > EN abs max 8.4 V (SLVSBB4G p5). Surge-only stress. Fix: raise ratio (R1 680k/R2 82k
  or zener clamp) so V_EN<8.4 V at 65 V; keeps startup ~9.7 V.
- F2 DEGRADED/cost: dome_legacy IS on the panel (panel_bom: U601 LTR-390UV-01 C492374, U602 TSL25911FN,
  U603 GUVB-C31SM hand-fit, obsolete) and in order_lcsc/order_elsewhere (incl. MikroE 932-MIKROE-4145
  desolder workaround), while README claims "not on the panel, not in the order files". Ordering as-is pays
  for a useless board + obsolete parts. Fix: drop dome_legacy from panel and order files, or justify need.
- F3 RISK: during TX burst, HC4052 selected pin sees transducer AC (12 Vpp) via 47k; ESD clamp injection
  ~0.17 mA — below latch-up risk but technically exceeds Vin<=VCC spec; acceptable, bench-verify.
- F4 RISK: in ROM-boot flashing window, USART2_RX=PA3 sits at VREF 1.65 V mid-level; a spurious 0x7F could
  divert ROM scanner to USART loop before I2C detect. Flash early after reset; bench-repeat flash cycle.
- F5 RISK/bench: 40 kHz transducer ring-down vs 160 us flight at D=55 mm — mitigated by EN-low output-low
  clamp (BAV99 antiparallel to driven-low output + 330R on B pin); needs bench blanking-time proof.

## Not run / unknown
- HC4052, SMAJ36A (Vc=58.1V assumed vs 65V abs max — OK margin), SGP41/SHT40 pin maps (Sensirion standard,
  matched expected functions but datasheet PDF not fetched), LM2903 pinout (standard 393 footprint),
  74HC4052 crosstalk figure, GUVB-C21SD pad1=anode marking, XIAO-C6 silkscreen pin order (reasoned only).
