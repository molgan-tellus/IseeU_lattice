# CLAUDE_HANDOFF — arbetsanteckning för nästa session

(Skriven av Claude för Claude, 2026-08-04. Människoläsbar status finns i STATUS.md.)

## Projektkontext i en mening

Viltkamera-liknande system: OV7670 → iCE40UP5K med logiknät (difflogic-stil,
~10k 2-ingångsgrindar, 64×64 termometer-binariserad gråskala) klassificerar
människa/bil/djur/bakgrund → nivåstyrd WAKE väcker sovande ESP32-P4 →
SPI-registerprotokoll (0x01 STATUS, 0x02 READ_EVENT, 0x03 READ_FRAME,
0x04 POP/ACK, 0x05 CONFIG) tömmer händelse-FIFO i FPGA:ns 128 KB SPRAM →
FAT32 på microSD. APS6404 8MB QSPI-PSRAM för större bevisbilder.

## Vad som levererades idag

Komplett KiCad 9-utkast i repo-roten: sch (ERC 0/0), pcb 80×50 mm, 60
footprints placerade, nät satta, INGEN routing. Genererat programmatiskt —
se `tools/`.

## Kritiskt att veta om tools/

- `tools/gen_lattice.py` skriver **Lattice.kicad_sch, .kicad_pro,
  sym-lib-table, fp-lib-table, Lattice_Custom.kicad_sym, Lattice.pretty/**.
  `tools/gen_pcb.py` (kör pcbnew-python) importerar gen_lattice (= skriver om
  schemat som bieffekt!) och bygger **Lattice.kicad_pcb**.
- **Kör INTE skripten om användaren har börjat redigera i KiCad GUI** — allt
  handgjort skrivs över. Strukturändringar: ändra i skripten och regenerera,
  ELLER redigera i KiCad och låt skripten vara historik.
- Skripten är självständiga (symbols.json ligger i tools/, sökvägar relativa
  till skriptfilen). Verifierat körbara efter flytten.
- Sanity-kedjan som användes: `kicad-cli sch export netlist` → jämför mot
  `gen.NETS` (250/250 OK) → `kicad-cli sch erc` (0/0) → bbox-kollisionscheck
  via pcbnew (0 överlapp >0.5 mm²) → `kicad-cli pcb render`.

## Design-fakta (single source of truth = NETS/F i gen_lattice.py)

- FPGA-pinnval: kamera D0–D7=23,25,26,27,28,31,32,34; PCLK=35 (**G0**),
  HREF=36, VSYNC=37, XCLK=38; 12 MHz osc→20 (**G3**); PSRAM CE/SCLK/SIO0–3 =
  44/45/46/47/48/2; WAKE=3; MCU-SPI på dedikerade konfigpinnar
  SO=14/SCK=15/SS=16/SI=17 (delas: CRAM-laddning + FIFO-läsning);
  CDONE=7 (pull-up R17!), CRESET=8; LED 39/40 (RGB-drivare, aktiv låg);
  PMOD=9,10,11,12,13,18,19,21; NC: 4,6,41,42,43.
- Kraft: 5V→AMS1117-3.3; AP2112K-1.2 (U6, kärna); AP2112K-2.5 (U7, VPP);
  VCCPLL via FB1 på eget nät **+1V2_PLL**.
- Gotchas som kostade tid: (1) ICE40-symbolen har **gömd staplad pinne 30**
  (VCC) — hanteras i gen_pcb `hidden_extra`; USB-C-symbolen (14P) har staplade
  extra VBUS/GND-pads, matchar HRO-footprintens A9/B4/B9/A12/B1/B12 via
  `PCB_EXTRA`. (2) PinSocket-footprints har origo i pinne 1 → placering i
  gen_pcb är **bbox-centrumbaserad** (SetPosition→rotera→Move-delta).
  (3) Schemapositioner måste snappas till 2,54-raster, annars 63 st
  endpoint_off_grid. (4) DM3AT-footprintens bbox inkluderar kortgrafiken.

## Placeholders (spärrar routing)

1. U1 = påhittad DIP-30-pinnkarta. Väntar på val av P4-modul → uppdatera
   P4_PINS + NETS["U1"] + footprint (eller redigera direkt i KiCad).
2. J2 OV7670-pinnordning overifierad. 3. Ev. batteridel saknas (öppet beslut).
4. Monteringshål saknas.

## Lagerfakta (kollade 2026-08-04, LCSC)

ICE40UP5K-SG48I C2678152: 705 st, $8,56/st, JLCPCB Extended. HX8K-CB132: 56 st.
ECP5 LFE5U-25F-7BG256I: 383 st (fallback om nätet inte ryms). WLCSP-UP5K: slut.

## Rimlig nästa-steg-kö

1. Om användaren valt P4-modul: mappa om U1, lägg monteringshål (M3 i hörnen),
   sedan routing (kamerabuss + QSPI kort/sammanhållet, plan under).
2. Mjukvarusidan är orörd och kan startas parallellt: Python-träningspipeline
   (difflogic, CIFAR-100-superklasser → människa/fordon/djur/övrigt; WiSARD
   som baseline), export till bitvis C-inferens + Verilog. Föreslagen struktur:
   `sw/train/`, `sw/export/`, `rtl/`, `fw/` — inget av detta finns ännu.
3. Användaren kör på svenska; håll leveranser på svenska.
