# Lattice — projektstatus

**Datum:** 2026-08-04 · **Fas:** hårdvaruutkast klart, väntar på granskning

## Vad projektet är

En snabb, strömsnål klassificerare som med ett logiknät i FPGA avgör om kameran
ser **människa, bil eller djur**. Vid detektion väcks en sovande MCU som sparar
bevisbild + metadata på microSD. Tänkt för batteridrivet fältbruk
(viltkamera-scenario).

## Läge just nu

**Klart:**

- Arkitekturen är vald och dokumenterad: OV7670-kamera → iCE40UP5K-FPGA
  (differentiable logic gate network, ~10k grindar, 64×64 binariserad ingång)
  → nivåstyrd WAKE-signal → ESP32-P4 läser händelse-FIFO via SPI → microSD.
  8 MB QSPI-PSRAM (APS6404) som utökad bildbuffert.
- Komplett KiCad 9-utkast: **schema med ERC 0 fel/0 varningar**, nätlista
  maskinverifierad (250/250 pinnkopplingar), **80×50 mm-kort med alla 60
  komponenter placerade och nät tilldelade**. Routing är medvetet inte påbörjad.
- Granskningsunderlag: `Lattice_schema.pdf` och `Lattice_kort_topp.png`.
- Lagerläge kontrollerat (LCSC/JLCPCB, 2026-08-04): iCE40UP5K-SG48I **705 st**
  à $8,56 (C2678152, Extended part hos JLCPCB) — inga inköpshinder.

**Inte gjort ännu:**

- Routing, tillverkningsfiler. (Monteringshål H1–H4 och FPGA-prog-headern J7
  tillkom 2026-08-04; nätlistan är nu 258 pinnkopplingar, 65 footprints.)
- All mjukvara: träningspipeline för logiknätet, FPGA-gateware (Verilog),
  MCU-firmware.

## Öppna beslut (blockerar routing)

1. **Vilken ESP32-P4-modul/devkort?** U1 i schemat är en medveten placeholder
   (DIP-30) — pinnkartan måste mappas mot vald modul. Obs: P4 saknar WiFi/BT;
   vill vi ha trådlöst krävs en ESP32-C6 bredvid.
2. **Vilken OV7670-modul?** Pinnordningen på stiftlisten varierar mellan
   tillverkare — J2 måste verifieras mot den fysiska modulen.
3. **Batteridrift ja/nej?** Vid ja tillkommer Li-ion-cell, laddkrets
   (BQ24074-klass) och skydd; USB-C blir laddport.

## Nästa steg (föreslagen ordning)

1. Granska schemat (PDF) — särskilt kraftträdet och SPI-delningen
   (bitströmsladdning + FIFO-läsning på samma buss).
2. Lås de tre besluten ovan, uppdatera U1/J2.
3. Monteringshål + routing (känsliga nät: kamerabuss, QSPI — korta och
   sammanhållna, referensplan under).
4. Parallellt: starta mjukvarusidan — Python-träningspipeline (difflogic på
   CIFAR-100-superklasser) med WiSARD som referens, export till C-inferens och
   Verilog.

## Filer

Se `README.md` för fillista och arkitekturdetaljer.
`CLAUDE_HANDOFF.md` är Claudes egen arbetsanteckning för nästa session.
