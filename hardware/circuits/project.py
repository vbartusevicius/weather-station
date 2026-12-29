"""What only this project knows (see boardkit.project)."""

import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LIBRARY = "gateway"

PASSIVES = {
    ("R", "1R", "0805"): ("C25271", "UNI-ROYAL", "0805W8F100KT5E"),
    ("R", "470k", "0805"): ("C17709", "UNI-ROYAL", "0805W8F4703T5E"),
    ("R", "330k", "0805"): ("C17629", "UNI-ROYAL", "0805W8F3303T5E"),
    ("R", "330R", "0805"): ("C17630", "UNI-ROYAL", "0805W8F3300T5E"),
    ("R", "680R", "0805"): ("C17798", "UNI-ROYAL", "0805W8F6800T5E"),
    ("R", "750R", "0805"): ("C17818", "UNI-ROYAL", "0805W8F7500T5E"),
    ("R", "1k", "0805"): ("C17513", "UNI-ROYAL", "0805W8F1001T5E"),
    ("R", "2k2", "0805"): ("C17520", "UNI-ROYAL", "0805W8F2201T5E"),
    ("R", "6k49", "0805"): ("C17769", "UNI-ROYAL", "0805W8F6491T5E"),
    ("R", "82k5", "0805"): ("C276314", "YAGEO", "RC0805FR-0782K5L"),
    ("R", "130k", "0805"): ("C17450", "UNI-ROYAL", "0805W8F1303T5E"),
    ("R", "140k", "0805"): ("C17460", "UNI-ROYAL", "0805W8F1403T5E"),
    ("R", "10R", "0805"): ("C17415", "UNI-ROYAL", "0805W8F100JT5E"),
    ("R", "6k8", "0805"): ("C17772", "UNI-ROYAL", "0805W8F6801T5E"),
    ("R", "47k", "0805"): ("C17713", "UNI-ROYAL", "0805W8F4702T5E"),
    ("R", "1M", "0805"): ("C17514", "UNI-ROYAL", "0805W8F1004T5E"),
    ("R", "4M7", "0805"): ("C17674", "UNI-ROYAL", "0805W8F4704T5E"),
    ("R", "10M", "0805"): ("C2778934", "UNI-ROYAL", "HV05W8F1005T5E"),
    ("R", "120R", "0805"): ("C17437", "UNI-ROYAL", "0805W8F1200T5E"),
    ("R", "390R", "0805"): ("C17655", "UNI-ROYAL", "0805W8F3900T5E"),
    ("R", "30k", "0805"): ("C17621", "UNI-ROYAL", "0805W8F3002T5E"),
    ("R", "511k", "0805"): ("C17735", "UNI-ROYAL", "0805W8F5113T5E"),
    ("R", "3k3", "0805"): ("C26010", "UNI-ROYAL", "0805W8F3301T5E"),
    ("R", "4k7", "0805"): ("C17673", "UNI-ROYAL", "0805W8F4701T5E"),
    ("R", "5k1", "0805"): ("C27834", "UNI-ROYAL", "0805W8F5101T5E"),
    ("R", "27k", "0805"): ("C17593", "UNI-ROYAL", "0805W8F2702T5E"),
    ("R", "150k", "0805"): ("C17470", "UNI-ROYAL", "0805W8F1503T5E"),
    ("C", "47p C0G 50V", "0805"): ("C14857", "Samsung", "CL21C470JBANNNC"),
    ("R", "10k", "0805"): ("C17414", "UNI-ROYAL", "0805W8F1002T5E"),
    ("R", "20k", "0805"): ("C4328", "UNI-ROYAL", "0805W8F2002T5E"),
    ("R", "22k", "0805"): ("C17560", "UNI-ROYAL", "0805W8F2202T5E"),
    ("R", "51k", "0805"): ("C17737", "UNI-ROYAL", "0805W8F5102T5E"),
    ("R", "10k2", "0805"): ("C17402", "UNI-ROYAL", "0805W8F1022T5E"),
    ("R", "33k2", "0805"): ("C37252", "UNI-ROYAL", "0805W8F3322T5E"),
    ("R", "53k6", "0805"): ("C21398", "UNI-ROYAL", "0805W8F5362T5E"),
    ("R", "200k", "0805"): ("C17539", "UNI-ROYAL", "0805W8F2003T5E"),
    ("R", "100k", "0805"): ("C149504", "UNI-ROYAL", "0805W8F1003T5E"),
    ("R", "120k", "0805"): ("C17436", "UNI-ROYAL", "0805W8F1203T5E"),
    ("R", "390k", "0805"): ("C17656", "UNI-ROYAL", "0805W8F3903T5E"),
    ("R", "0R1", "1206"): ("C25334", "UNI-ROYAL", "1206W4F100LT5E"),
    ("R", "3R3", "1206"): ("C17945", "UNI-ROYAL", "1206W4F330KT5E"),
    ("R", "120R", "1206"): ("C17909", "UNI-ROYAL", "1206W4F1200T5E"),
    ("R", "680R", "1206"): ("C48533685", "FOJAN", "FRP1206F6800TS"),     # 1/2 W 1206 (EasyEDA data, 58k stock)
    ("R", "120R", "2512"): ("C7276687", "YAGEO", "RC2512FK-7W120RL"),    # 2 W "double power" 2512
    ("R", "330R", "1206"): ("C17930", "UNI-ROYAL", "1206W4F3300T5E"),
    ("R", "470R", "1206"): ("C4502", "UNI-ROYAL", "1206W4F4700T5E"),
    ("R", "27R", "2512"): ("C2791259", "UNI-ROYAL", "HP122WJ0270T4E"),   # 2 W high-power 2512
    ("R", "100R", "2512"): ("C24920", "UNI-ROYAL", "25121WJ0101T4E"),
    ("C", "18p C0G 50V", "0805"): ("C113825", "YAGEO", "CC0805JRNPO9BN180"),
    ("C", "22p C0G 50V", "0805"): ("C105623", "YAGEO", "CC0805JRNPO9BN220"),
    ("C", "3n3 50V", "0805"): ("C107149", "YAGEO", "CC0805KRX7R9BB332"),
    ("C", "470p C0G 50V", "0805"): ("C62771", "YAGEO", "CC0805JRNPO9BN471"),
    ("C", "47n 50V", "0805"): ("C53134", "Samsung", "CL21B473KBCNNNC"),
    ("C", "33n 50V", "0805"): ("C1739", "FH", "0805B333K500NT"),
    ("C", "18n 50V", "0805"): ("C520032", "YAGEO", "CC0805JRX7R9BB183"),
    ("C", "22n 50V", "0805"): ("C1729", "Samsung", "CL21B223KBANNNC"),
    ("C", "1n 50V", "0805"): ("C46653", "Samsung", "CL21B102KBCNNNC"),
    ("C", "33p C0G 50V", "0805"): ("C107115", "YAGEO", "CC0805JRNPO9BN330"),
    ("C", "220p C0G 50V", "0805"): ("C107112", "YAGEO", "CC0805JRNPO9BN221"),
    ("C", "10n 50V", "0805"): ("C1710", "Samsung", "CL21B103KBANNNC"),
    ("C", "68p C0G 50V", "0805"): ("C107120", "YAGEO", "CC0805JRNPO9BN680"),
    ("C", "100n 100V", "0805"): ("C28233", "Samsung", "CL21B104KCFNNNE"),
    ("C", "2u2 100V", "1206"): ("C170101", "Samsung", "CL31B225KCHSNNE"),
    ("C", "100n 50V", "0805"): ("C28233", "Samsung", "CL21B104KCFNNNE"),
    ("C", "220n 50V", "0805"): ("C5378", "Samsung", "CL21B224KBFNNNE"),
    ("C", "10u 10V", "0805"): ("C15850", "Samsung", "CL21A106KAYNNNE"),
    ("C", "1u 50V", "0805"): ("C28323", "Samsung", "CL21B105KBFNNNE"),
    ("C", "10u 25V", "0805"): ("C15850", "Samsung", "CL21A106KAYNNNE"),
    ("C", "10u 50V", "0805"): ("C440198", "Murata", "GRM21BR61H106KE43L"),
    ("C", "22u 25V", "0805"): ("C45783", "Samsung", "CL21A226MAQNNNE"),
    ("C", "47u 10V", "1206"): ("C96123", "Samsung", "CL31A476MPHNNNE"),
    ("C", "22u 25V", "1206"): ("C12891", "Samsung", "CL31A226KAHNNNE"),
}

UTILITY_ITEMS = ("Stainless Steel M6", "Elastomeric O-Ring", "IP68 Waterproof Compression Cable Gland",
                 "Non-siloxane", "Flanged PTFE dome", "JGS1 Fused Silica", "Crown cable")


def derived(variant):
    from blocks import mcu_xiao
    return {"mcu_pins": mcu_xiao.MCU_PINS}


def assembly_parts(variant, spec, parts):
    """Automatically build the off-board + hand-fitted assembly_parts list from
    parts.json of every board in `variant` and `spec.yaml`."""
    boards = spec["variants"][variant]["boards"]
    hand_by_mpn = {}
    for b in boards:
        for p in parts[b]:
            if p["assembly"] == "hand":
                entry = hand_by_mpn.setdefault(p["mpn"], {"p": p, "locs": []})
                entry["locs"].append(f"{b} {p['ref']}")

    items = []
    if "102010636" in hand_by_mpn:
        locs = ", ".join(hand_by_mpn["102010636"]["locs"])
        items.append({
            "item": "MCU module (hand-fitted into sockets)",
            "qty": len(hand_by_mpn["102010636"]["locs"]),
            "part": "Seeed Studio XIAO ESP32C6 (SKU 113991254, plus two 1x7 2.54 mm pin headers) or Pre-Soldered (SKU 102010636)",
            "description": f"ESP32-C6 module; plugs into two 5.08 mm sockets ({locs}). Cut the header pins to 3-4 mm below their plastic body. Flash it over USB before main goes into the case, where the USB-C socket cannot be reached. Plug the antenna into its U.FL socket before seating it",
            "source": "Plain: Seeed Studio / Antratek in stock; pre-soldered: Digi-Key 1597-102010636-ND out of stock (checked 2026-12-28)",
        })
        items.append({
            "item": "XIAO sockets (hand-soldered)",
            "qty": 2 * len(hand_by_mpn["102010636"]["locs"]),
            "part": "Samtec CES-107-01-G-S (1x7 2.54 mm closed-entry low-profile socket, 5.08 mm tall, gold)",
            "description": f"1x7 female header soldered into {locs}; XIAO stays detachable. Not the -02 version: its longer tails reach 4 mm below main",
            "source": "Digi-Key: 230 in stock (checked 2026-12-28)",
        })
    if "LTR-390UV-01" in hand_by_mpn:
        locs = ", ".join(hand_by_mpn["LTR-390UV-01"]["locs"])
        items.append({
            "item": "UV-A/UV-B Index & High-Noon ALS sensor IC (hand-reflowed)",
            "qty": len(hand_by_mpn["LTR-390UV-01"]["locs"]),
            "part": "Lite-On LTR-390UV-01 (LCSC C492374)",
            "description": f"2x2 mm 6-pin optical UV-A/UV-B + 157k lux ALS sensor ({locs}) under the PTFE dome diffuser",
            "source": "Digi-Key / Mouser / LCSC",
        })
    if "GUVB-C31SM" in hand_by_mpn:
        locs = ", ".join(hand_by_mpn["GUVB-C31SM"]["locs"])
        items.append({
            "item": "AlGaN True UV-B Sensor IC (hand-reflowed)",
            "qty": len(hand_by_mpn["GUVB-C31SM"]["locs"]),
            "part": "Genicom / GenUV GUVB-C31SM (2.0x2.3 mm 4-pin OLGA I2C 0x39)",
            "description": f"Intrinsic wide-bandgap AlGaN UV-B (240-320 nm) digital I2C sensor on dome PCB ({locs}); primary UV-index source, fused 80/20 with U1",
            "source": "GenUV / Digi-Key / Mouser",
        })
    for mpn, band, data, dk in (
            ("GUVB-C21SD", "UV-B", "AlGaN, 240-320 nm, 0.11 A/W at 300 nm", "2096-GUVB-C21SDCT-ND in stock, exact quantity not exposed; indexed distributor stock 5863 (checked 2026-12-26)"),
            ("GUVA-C22SD", "UV-A", "GaN, 240-370 nm, 0.14 A/W at 350 nm", "2096-GUVA-C22SDCT-ND: 2682 in stock, $6.44 qty1 (checked 2026-12-26)")):
        if mpn in hand_by_mpn:
            locs = ", ".join(hand_by_mpn[mpn]["locs"])
            items.append({
                "item": f"{band} photodiode (hand-reflowed)",
                "qty": len(hand_by_mpn[mpn]["locs"]),
                "part": f"Genicom {mpn} (COB2418 1.8 x 2.4 x 1.0 mm, pad 1 = anode)",
                "description": f"{data} Schottky photodiode, zero-bias into the TLV9062 transimpedance stage ({locs}); "
                               "not stocked at LCSC / JLCPCB",
                "source": f"Digi-Key {dk}",
            })
    if "AS3935-BQFT" in hand_by_mpn:
        locs = ", ".join(hand_by_mpn["AS3935-BQFT"]["locs"])
        items.append({
            "item": "Franklin Lightning Sensor IC (hand-reflowed)",
            "qty": len(hand_by_mpn["AS3935-BQFT"]["locs"]),
            "part": "ScioSense AS3935-BQFT (LCSC C3178344)",
            "description": f"4x4 mm MLPQ-16 lightning strike distance & energy detector ({locs})",
            "source": "Digi-Key / Mouser / LCSC",
        })
    if "MA5532-AE" in hand_by_mpn:
        locs = ", ".join(hand_by_mpn["MA5532-AE"]["locs"])
        items.append({
            "item": "AS3935 lightning antenna (hand-soldered)",
            "qty": len(hand_by_mpn["MA5532-AE"]["locs"]),
            "part": "Coilcraft MA5532-AED (100 uH +/-2 %, 11.7 x 3.5 mm open ferrite rod) or Premo SDTR1103-HF1-0100J (100 uH, 11.8 x 3.6 mm, same pads; then R26 = 6.8k)",
            "description": f"ScioSense AS3935-AN04 recommended antenna ({locs}); tuned with 2x 470 pF C0G + the AS3935 internal 0..120 pF array",
            "source": "Coilcraft direct (coilcraft.com, MA5532-AEB cut tape / MA5532-AED reel: 2416 in stock, $1.36 qty1, checked 2026-12-26) / Mouser 994-MA5532-AE (restricted: not sold to the EU / LT region); not at Digi-Key or LCSC. alternative on the same pads: Premo SDTR1103-HF1-0100J (grupopremo.com; not at Digi-Key)",
        })

    items.append({
        "item": "Dome riser pin header (loose, joins crown J10 and dome J1)",
        "qty": 1,
        "part": "Samtec TSW-104-08-G-S (1x4 2.54 mm, 0.64 mm square pins, 2.54 mm body, 5.08 / 5.84 mm pins)",
        "description": "Cut the pins to 4.0-4.5 mm on both sides, push it into crown J10, then push the dome on until both sockets touch the body. The sockets are not keyed: pin 1 of dome J1 must sit over pin 1 of crown J10 (turned round, 3V3 meets SCL)",
        "source": "Digi-Key / Mouser (stock NOT CHECKED); any 1x4 2.54 mm header with >= 4 mm pins on both sides fits",
    })

    # Off-board sensors & transducers
    items.append({
        "item": "Waterproof 40 kHz Ultrasonic Transceivers (IP68) + 2-Pin JST-SH Pigtails",
        "qty": 4,
        "part": "Same Sky CUSA-TR65-065-2200-TH68 (Ø 14 x 9 mm aluminium, IP68, transceiver, 40 kHz, 150 Vp-p, -40..+80 C, 2200 pF, beam 120 x 65 deg at -6 dB: mount all four with the same pin orientation so the narrow 65 deg axis lies the same way) in the Ø 15.6 mm leg bores + 4x 2-pin JST-SH pigtails (pin 1 = A, pin 2 = B; driven differentially). Cut the pins to ~2 mm and solder the wires on: the bay behind the can is 3.8 mm deep. Not suitable: PUI UTR-1440K-TT-R (IP65 only); 10 mm EU10AIF40H07T/R (split transmitter / receiver pair, no drive or temperature rating)",
        "description": "4 horizontal transceivers in a direct horizontal path (D = 55.0 mm, cos_alpha = 1.0, no reflector), seated in the bores of the four split legs in struts.stl and held by their front clamping collars; the pigtails go up through the leg throats and the crown_base floor into crown J2..J5 (BM02B-SRSS-TB, LCSC C160388). Drive is ~22 Vp-p H-bridge bursts from +12V_HEAT (15 % of the 150 Vp-p rating). All four must be the same type; re-run the still-air calibration (us_delay_us) after changing it",
        "source": "Digi-Key 2223-CUSA-TR65-065-2200-TH68-ND: 298 immediate/283 indexed, $4.72 qty1 (checked 2026-12-26)",
    })
    items.append({
        "item": "27 mm Piezoelectric Haptic Rain Discs (4-Axis Array on FR-4 Rain Ring)",
        "qty": 4,
        "part": "Same Sky CEB-27D44 (Ø 27 x 0.51 mm brass/ceramic piezo diaphragm, 4.6 kHz, 16 nF, UL1571 wire leads)",
        "description": "4 discs bonded dry (brass face only, thin rigid cyanoacrylate Loctite 401) to the underside of the 0.8 mm white FR-4 `rain_ring` PCB at E/N/W/S (r = 28.7 mm, leaving the SW AS3935 lightning antenna zone clear), trimmed leads soldered to TP1..TP4, wired via an open C-arc pair on B.Cu to rain_ring J1 -> single 60 mm 2-pin JST-SH cable -> crown J6",
        "source": "Digi-Key 102-1127-ND: 4114 in stock, $1.72 qty1; Mouser 490-CEB-27D44 indexed 195 (checked 2026-12-26)",
    })
    items.append({
        "item": "Uncoated Double-Domed Sapphire Watch Crystal Ø 20.0 mm (default UV / light cover)",
        "qty": 1,
        "part": "Stock uncoated synthetic sapphire (Al2O3) double-domed watch crystal Ø 20.0 mm, 1.5 mm edge (1.0-1.5 mm fits), dome rise >= 2.5 mm (total H ~4.0 mm, NO AR coating) + 0.4 mm Hytrel/nylon watch L-gasket. See enclosure/drawings/sapphire_dome.svg",
        "description": "Default cover in the 4-spoke PA12 spider `crown` top: top-seated in the Ø 20.9 x 0.8 mm zero-lip bezel with a 0.4 mm watch L-gasket (+ silicone-free flexible PU micro-bead); no M22 retainer nut needed. Transmits ~78-82 % UV-B (280-315 nm), ~81-84 % UV-A (315-400 nm), and ~84-86 % visible (optics_transmission ~0.82, ~7.5x brighter than PTFE at dawn/dusk) with <= -3 deg horizon view and Mohs 9 hail resistance",
        "source": "McCaw double-domed sapphire 20.0 mm: in stock, exact quantity not published, $25.95; Jules Borel SRD200 low stock 2 at $36.25; order transparent WITHOUT AR coating (checked 2026-12-26)",
    })
    items.append({
        "item": "Flanged PTFE dome diffuser (alternative cover for crown_ptfe, turned part)",
        "qty": 0,
        "part": "Turned virgin (unfilled, non-porous) white PTFE dome with a Ø 20.4 x 1.5 mm flange, flat on both faces, 0.8 mm wall, in one of two shapes: LATHE version (Ø 17.8 mm cylinder, flat top, 2 mm edge radius, 7.5 mm tall; enclosure/ptfe_dome_lathe.step + drawings/ptfe_dome_lathe.svg) or CNC version (Ø 17.8 mm hemisphere; enclosure/ptfe_dome_cnc.step + drawings/ptfe_dome_cnc.svg)",
        "description": "Alternative cover for the solid PA12 `crown_ptfe` top (same print plate as `crown`): 18 x 1.0 mm O-ring squeezed 25 % flat between the flange top and the collar lip; printed M22x1.5 dome nut (struts.stl) pushes the flat flange bottom, hand-tight. ~10-12 % diffuse transmission, spectrally flat 250-2500 nm (firmware optics_transmission 0.11)",
        "source": "PCBWay CNC (PTFE) / AliExpress custom turning / local lathe (~$2-10 per part)",
    })
    items.append({
        "item": "Particulate Matter Sensor Module (PM1.0/2.5/10)",
        "qty": 1,
        "part": "Plantower PMSA003I (I2C 0x12, 38.0x35.0x11.8 mm, inlet and fan exhaust on the same face, e.g. Adafruit 4505)",
        "description": "Lies face-down on the left half of the base.stl bay beside main, openings edge outward (fan toward the rear): the inlet/fan face seals onto two duct chambers whose floor slits draw and exhaust outside air only; held by two snap hooks",
        "source": "Adafruit 4505 bare PMSA003I: in stock, exact quantity not published, $39.95; Mouser 485-4505 only 4 < need 7 (checked 2026-12-26; the 4632 breakout does not fit the duct bed)",
    })
    items.append({
        "item": "PMSA003I harness + duct gasket",
        "qty": 1,
        "part": "Samtec FFSD-05-D-06.00-01-N (2x5 1.27 mm Tiger Eye IDC ribbon, 152.4 mm, 30 AWG; cut off one end) + JST ZHR-6 at the main J4 end; 2.0 mm closed-cell EPDM foam strip (1.2 mm wide, on the duct chamber wall tops)",
        "description": "Harness: keep the IDC socket on the module, cut the other end and crimp four ribbon wires into the ZHR-6 (JST SZH-003T-P0.5, 28-32 AWG): J4 pin 1 +5V -> wire 1 (VCC), pin 2 GND -> wire 3 (GND), pin 3 SDA -> wire 9, pin 4 SCL -> wire 7; cut wires 2, 4, 5, 6, 8, 10 back (module pins 1/2 and 3/4 are the same supply pins; 5/10 RESET/SET and 6/8 stay open: internal pull-ups)",
        "source": "Samtec FFSD-05-D-06.00-01-N stock 4578, $11.37 qty1 (exact 150 mm FFSD-05-D-05.91-01-N out of stock, checked 2026-12-26) / LCSC (ZHR-6, crimps) / foam: local hardware",
    })
    items.append({
        "item": "Crown cable (12-pin JST-SH) + probe and power jumpers (10-pin JST-SH)",
        "qty": 3,
        "part": "300 mm crown cable of 12 LOOSE 28-30 AWG wires with insulation OD <= 0.8 mm (the largest JST SH takes; e.g. pre-crimped SH leads), no round jacket or sleeve: the raceway in the North leg is only 2.4 mm deep in its slanted sections, SHR-12V-S-B plug on both ends wired pin 1 <-> pin 1 (main J2 <-> crown J1, ~234 mm routed path + slack to plug it with the pagoda lifted) + 130 mm 10-wire SHR-10V-S-B jumper, pin 1 <-> pin 1 (main J3 <-> probe J1) + a second 60 mm 10-wire SHR-10V-S-B jumper, pin 1 <-> pin 1 (main J5 <-> power J1). Crimping the crown end after threading needs SSH-003T-P0.2 contacts and an SH-capable crimper (JST WC-240, or an Engineer PA-09 / IWISS SN-01BM class tool)",
        "description": "main J2 and crown J1 are 12-pin BM12B-SRSS-TB. The crown cable passes the 15 x 14 mm umbrella window, the 4.1 mm deep rear conduit of probe_sleeve_back and the North 270 deg universal leg, where the wires lie flat in two layers; crimp one end after threading it through the leg's ring nut",
        "source": "Digi-Key / Mouser / LCSC / AliExpress",
    })
    for item, qty, part in (
            ("JST SH 12-pin housing (crown cable, both ends)", 2, "JST SHR-12V-S-B(LF)(SN) (LCSC C265336)"),
            ("JST SH 10-pin housing (probe and power jumpers, both ends)", 4, "JST SHR-10V-S-B (LCSC C394370)"),
            ("JST SH 2-pin housing (4 transducer pigtails + 2-end rain_ring J1 <-> crown J6 cable)", 6, "JST SHR-02V-S-B (LCSC C246754)"),
            ("JST SH crimp contacts, 28-32 AWG (24 crown cable + 40 probe and power jumpers + 12 transducer/rain pigtails)", 76, "JST SSH-003T-P0.2 (LCSC C160231)"),
            ("JST ZH 6-pin housing (PMSA003I harness, main J4 end)", 1, "JST ZHR-6 (LCSC C160379)"),
            ("JST ZH crimp contacts, 28-32 AWG (PMSA003I harness, 30 AWG ribbon wires)", 4, "JST SZH-003T-P0.5 (LCSC C263766)")):
        items.append({"item": item, "qty": qty, "part": part,
                      "description": "Connector parts for the harnesses above (crimp with an SH / ZH-capable tool)",
                      "source": "LCSC"})
    items.append({
        "item": "Stainless Steel M6 Fastener Set (Pagoda Through-Bolts & Mast Clamp Bolts)",
        "qty": 1,
        "part": "4x M6x55 DIN 7984 LOW-HEAD socket cap screws (head 10 x 3.5 mm; a standard ISO 4762 head hits the probe board) + 4x ISO 4032 M6 nuts (pagoda stack) + 6x M6x35 hex bolts + 12x M6 washers (ISO 7089, Ø 12 mm: the 3 bolt rows are only 13 mm apart) + 6x M6 locknuts (40 mm tall mast clamp, 31 mm pole engagement)",
        "description": "A4-70 / 316 stainless steel fasteners clamping the 5-plate pagoda stack (through the Ø 6.2 mm column bores) and clamping the mast saddle: direct grip on Ø 32-34 mm poles, Ø 24-32 mm poles with the printed mast_shims (4 sizes, 31 mm tall)",
        "source": "Local hardware / McMaster-Carr / Mouser",
    })
    items.append({
        "item": "Elastomeric O-Ring Seal Set (24 Rings)",
        "qty": 1,
        "part": "3x 90 x 2.0 mm EPDM/NBR 70A O-rings (base<->pagoda, pagoda<->wind_tunnel, crown_base<->crown: glands sized for 2.0 mm, a 1.5 mm ring does not seal) + 1x 21 x 1.5 mm O-ring (probe_sleeve bottom) + 11x 15 x 1.5 mm O-rings (top and bottom stud of each leg, 3 blind cap nuts) + 8x 13 x 1.0 mm O-rings (transducer cans) + 1x 18 x 1.0 mm O-ring (alternative crown_ptfe PTFE dome flange; default spider crown uses a 0.4 mm watch L-gasket + flexible silicone-free PU sealant Sikaflex-291i/221)",
        "description": "Standard metric EPDM/nitrile O-rings (or 3D-printed in TPU 95A from orings.stl) sealing all 3 bayonet joints, the bottom pagoda bulkhead, the leg studs, the cap nuts, the transducer cans, and the optional PTFE dome flange",
        "source": "Local hardware / McMaster-Carr / TPU 95A print",
    })
    items.append({
        "item": "IP68 Waterproof Compression Cable Gland (M12x1.5 / PG7)",
        "qty": 1,
        "part": "LAPP SKINTOP SL-M 12x1.5 black (S2507; IP68, cable Ø 3.5-7 mm) + LAPP SKINDICHT SM-M 12x1.5 brass locknut (52103000; 15 mm across flats, 3 mm thick). Not S2607: it clamps only up to Ø 5 mm. For a cable of Ø 1-5 mm take S2607 instead",
        "description": "Mounts in the single center Ø 12.2 mm bulkhead hole of base.stl (the brass locknut seats in the 15.4 mm internal hex recess, the 17 mm plastic one does not fit; knurled compression dome sits inside the Ø 26 mm protected upper mast chamber above the pole stop). The dome nut reaches below the pole stop into the mast: the mast must be a hollow tube with >= 18 mm inside diameter (e.g. 33.7 x 3.2 mm steel pipe, ID 27.3 mm) and the supply / RS-485 cable runs down inside it",
        "source": "Digi-Key S2507 (in stock on several regional sites, 2026-12-29); locknut 52103000: Buerklin 12H6880, stock not checked",
    })
    items.append({
        "item": "2.4 GHz U.FL (IPEX-1) Flexible PCB Dipole Antenna (dual-band parts also fit; the ESP32-C6 uses 2.4 GHz only)",
        "qty": 1,
        "part": "Molex 1461530100 (LCSC C152350; 2.4 / 5 GHz flexible dipole, 100 mm U.FL coax; alternative Taoglas FXP830)",
        "description": "Plugs into XIAO ESP32-C6 U.FL jack (activated via GPIO3=LOW, GPIO14=HIGH); stick it (its own adhesive) horizontally on the inner bay wall above the umbrella, away from the main board (V1 has no printed cradle)",
        "source": "Mouser / Digi-Key / LCSC",
    })
    items.append({
        "item": "3D-printed roof enclosure parts (13 parts on 8 print plates)",
        "qty": 8,
        "part": "enclosure/print/<plate>.stl: base, orings, pagoda, wind_tunnel, probe_sleeve (front + back), mast_clamp (+ mast_shims), struts (+ transducer_adapters), crown (+ crown_ptfe + crown_base) — assembled-position references in enclosure/{base,mast_clamp,orings,probe_sleeve_back,probe_sleeve_front,pagoda,wind_tunnel,struts,crown_base,crown,crown_ptfe,mast_shims,transducer_adapters}.stl",
        "description": "Order/print the 8 enclosure/print/<plate>.stl files: all bodies laid out >= 6 mm apart, so captive and stacked bodies (umbrella, reset button, louver plates, strut halves, nuts, shims) are never printed fused. MJF PA12 or UV-stabilised ASA (TPU 95A only if printing orings); clamped to the mast with 6x M6x35 bolts",
        "source": "printed",
    })
    items.append({
        "item": "Non-siloxane polyurethane conformal coating & potting resin",
        "qty": 1,
        "part": "Electrolube URC / Humiseal 1A33 polyurethane coating (-65..+130 C) + 2-part polyurethane resin",
        "description": "Mask the silkscreened NO-COAT sensor windows (SHT40, SCD41, SGP41, BMP585, dome optics) with Kapton tape; coat both sides of main, power, probe and crown and the underside of dome, and pot the probe J1 connector cofferdam cup (NEVER use RTV silicone near the SGP41: its vapours poison the MOx gas sensor)",
        "source": "Mouser / Digi-Key / TME",
    })
    for it in items:
        it["category"] = ("printed" if it["source"] == "printed" else
                          "utility" if it["item"].startswith(UTILITY_ITEMS) else "electronics")
    return items


def after_release(root):
    """The release README (with the size of the released panel) and the top-crown legend artwork."""
    import pcbnew
    panel = root / "panel/panel.kicad_pcb"
    if not panel.exists():   # a board failed before the first panel was built
        return
    box = pcbnew.LoadBoard(str(panel)).GetBoardEdgesBoundingBox()
    size = f"{(box.GetWidth() - 100000) / 1e6:.1f} × {(box.GetHeight() - 100000) / 1e6:.1f} mm"   # less the 0.1 mm line
    template = (REPO / "hardware/product/release_readme.md").read_text()
    (root / "README.md").write_text(template.replace("{panel_size}", size))
    for legend in (REPO / "mechanical/build" / root.name).glob("front_legend.[sp][vd][gf]"):
        shutil.copy(legend, root / "enclosure")
