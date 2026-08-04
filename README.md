# Lattice — logiknäts-klassificerare (utkast rev A)

Kamera → iCE40UP5K (logiknät klassificerar människa/bil/djur) → händelse väcker
ESP32-P4 → sparar bild + metadata på microSD.

## Filer

| Fil | Innehåll |
|---|---|
| `Lattice.kicad_pro/sch/pcb` | KiCad 9-projekt. Schema ERC-rent (0 fel, 0 varningar). Kort 80×50 mm med placerade footprints och tilldelade nät — **ej routat** |
| `Lattice_Custom.kicad_sym` | Projektsymbol: ESP32-P4-modul (placeholder) |
| `Lattice.pretty/` | Projektfootprint: DIP-30-placeholder för P4-modulen |
| `Lattice_schema.pdf`, `Lattice_kort_topp.png`, `Lattice_kort_3d.png` | Export för granskning |
| `tools/` | Genereringsskript (skriver ÖVER sch/pcb om de körs igen) |

## Arkitektur

- **U3 iCE40UP5K-SG48I**: kamerabuss på bank 0 (PCLK på global buffer G0),
  12 MHz-oscillator på G3, QSPI-PSRAM på bank 2, MCU-SPI på de dedikerade
  konfig-SPI-pinnarna — samma buss laddar bitström (CRAM) vid kallstart och
  läser händelse-FIFO i drift. CDONE har pull-up (R17), VCCPLL matas via
  ferrit FB1 (+1V2_PLL), VPP_2V5 från egen LDO (U7).
- **U1 ESP32-P4-modul**: sover; väcks av `WAKE` (nivåstyrd tills FIFO tömd),
  läser händelser via SPI, skriver FAT32 på microSD (4-bit SDMMC, pullupar
  R12–R16). Konfigurerar OV7670 via I²C (SCCB) vid boot, styr `CAM_PWDN`.
- **U4 APS6404L** (8 MB QSPI-PSRAM) för större bildbuffert/bevisbilder.
- **J2**: OV7670-modul på 2×9-hylsa. **J6**: PMOD (8 lediga FPGA-IO).
  **J5**: UART-debug. **J7**: FPGA-prog/bring-up-header (konfig-SPI + CRESET/
  CDONE) — extern SPI-programmerare kan ladda CRAM utan fungerande MCU-firmware.
  Knappar: EN, BOOT, USER. 4× M3-monteringshål i hörnen.
- Kraft: USB-C 5 V → AMS1117-3.3 → AP2112K-1.2 (FPGA-kärna) + AP2112K-2.5 (VPP).

## Medvetna placeholders — åtgärda före routing

1. **U1-pinnkartan är påhittad.** Välj konkret P4-modul/devkort och mappa om
   symbol + footprint (DIP-30-attrappen är två 1×15-lister, c/c 22,86 mm).
2. **J2-pinnordningen** varierar mellan OV7670-moduler — verifiera mot din.
3. SD-karddetekt oanvänd (DET → GND). ESP32-P4 saknar radio — lägg till
   ESP32-C6 om trådlöst behövs senare.
