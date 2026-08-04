# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Språk

Användaren arbetar på svenska — håll svar, dokument och leveranser på svenska.

## Vad projektet är

Ett KiCad 9-hårdvaruprojekt (ingen mjukvarukodbas ännu): viltkamera-liknande
klassificerare. OV7670-kamera → iCE40UP5K-FPGA med logiknät (difflogic-stil,
~10k grindar, 64×64 binariserad gråskala) klassificerar människa/bil/djur →
nivåstyrd WAKE väcker sovande ESP32-P4 → SPI-registerprotokoll tömmer
händelse-FIFO → FAT32 på microSD. APS6404 8 MB QSPI-PSRAM som bildbuffert.

Läs alltid `STATUS.md` (människoläsbar status), `README.md` (arkitektur/fillista)
och `CLAUDE_HANDOFF.md` (detaljerade arbetsanteckningar, pinnval, gotchas) vid
sessionsstart — de är projektets faktiska dokumentation och hålls uppdaterade.

**Läge:** schema ERC-rent, 80×50 mm-kort med 60 placerade footprints och satta
nät — **ej routat**. Routing blockeras av öppna beslut (se STATUS.md): val av
ESP32-P4-modul (U1 är en påhittad DIP-30-placeholder), verifiering av
J2/OV7670-pinnordning, batteridrift ja/nej, monteringshål saknas.

## Kommandon

KiCad 9 (`kicad-cli` 9.0.9) finns installerat. Verifieringskedjan som används:

```bash
kicad-cli sch erc Lattice.kicad_sch                    # mål: 0 fel / 0 varningar
kicad-cli sch export netlist Lattice.kicad_sch         # jämför mot gen.NETS (250/250)
kicad-cli pcb render Lattice.kicad_pcb -o kort.png     # visuell kontroll
kicad-cli sch export pdf Lattice.kicad_sch             # granskningsunderlag
```

Regenerering (se varningar nedan):

```bash
python3 tools/gen_lattice.py   # skriver sch, pro, lib-tabeller, symboler, Lattice.pretty/
python3 tools/gen_pcb.py       # kräver pcbnew-python; skriver Lattice.kicad_pcb
```

## Kritiskt om tools/ (generatorskripten)

- `tools/gen_lattice.py` är **single source of truth** för nätlista och
  komponenter via ordböckerna `NETS` och `F`. `gen_pcb.py` importerar
  gen_lattice — vilket **skriver om schemat som bieffekt** — och bygger PCB:n
  (placering i `PLACE`, bbox-centrumbaserad).
- **Kör INTE skripten om användaren har börjat redigera i KiCad GUI** — allt
  handgjort skrivs över utan förvarning. Två giltiga arbetsflöden: ändra i
  skripten och regenerera, ELLER redigera i KiCad och behandla skripten som
  historik. Blanda inte.
- **`PRJ` i båda skripten pekar på den gamla sökvägen `/home/gnu2/claude_2/Lattice`**
  — uppdatera till repo-roten innan körning, annars skrivs utdata fel (eller
  kraschar). Läsvägar (symbols.json) är relativa till skriptfilen och OK.
- Symboler extraheras ur `tools/symbols.json` (fördumpade KiCad-symboler) plus
  regex-parsning av systemets `/usr/share/kicad/symbols/`.

## Kända fällor (kostade tid — se CLAUDE_HANDOFF.md för detaljer)

- ICE40-symbolen har en **gömd staplad pinne 30** (VCC) — hanteras i gen_pcb
  via `hidden_extra`; USB-C-symbolens staplade VBUS/GND-pads mappas mot
  HRO-footprinten via `PCB_EXTRA`.
- PinSocket-footprints har origo i pinne 1 → placering i gen_pcb måste vara
  bbox-centrumbaserad (SetPosition → rotera → Move-delta).
- Schemapositioner måste snappas till 2,54 mm-raster (`snap()`), annars ger
  ERC massvis av `endpoint_off_grid`.
- **`Lattice.pretty/` saknas i arbetsträdet** men refereras av `fp-lib-table`
  och innehåller U1:s DIP-30-footprint. Den finns i
  `Lattice-backups/Lattice-2026-08-04_153541.zip` och återskapas även av
  gen_lattice.py. Packa upp eller regenerera innan footprint-redigering.

## Planerad mjukvarustruktur (finns inte ännu)

`sw/train/` (difflogic-träning, CIFAR-100-superklasser, WiSARD som baseline),
`sw/export/` (export till C-inferens + Verilog), `rtl/` (FPGA-gateware),
`fw/` (ESP32-P4-firmware). Kan startas parallellt med hårdvaruarbetet.
