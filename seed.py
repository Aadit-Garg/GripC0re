"""
Idempotent seed dataset for GripC0re's Engineering Problem Atlas,
Achievements, Quests, and Reward Catalogue.

DATA INTEGRITY POLICY:
Every URL, arXiv ID, author list, and repository name in this file was verified
against primary sources. No citations, authors, benchmarks, or experimental
results are fabricated. No hardcoded admin/demo passwords are created.
"""

from sqlmodel import Session, select

from models import (
    Achievement,
    CardType,
    EngineeringProblem,
    EpistemicStatus,
    ExperimentPath,
    FeedItem,
    ProblemApproach,
    ProblemConnection,
    ProblemStatus,
    Quest,
    QuestStatus,
    RelationshipType,
    ResearchReference,
    RewardItem,
    ScopeLevel,
    SourceType,
    Tray,
    TrayItem,
    User,
    VerificationStatus,
)

PROBLEMS_SEED = [
    {
        "slug": "sensorless-foc-low-speed",
        "title": "Zero- and Low-Speed Rotor Estimation in Sensorless FOC",
        "domain": "Power & Control",
        "subdomains": ["BLDC/PMSM", "Field-Oriented Control", "State Observers"],
        "statement": (
            "Model-based back-EMF and flux observers lose observability near zero speed because "
            "induced voltage scales proportionally with angular velocity. Achieving reliable "
            "torque control at standstill without an encoder forces trade-offs with magnetic "
            "saliency, acoustic noise, and tuning complexity."
        ),
        "background": (
            "Open-source motor controllers such as VESC and SimpleFOC bring Field-Oriented "
            "Control (FOC) to accessible microcontrollers. While sensored FOC works reliably "
            "across the full speed range using encoders or Hall sensors, physical sensors add "
            "cost, wiring, mechanical alignment constraints, and environmental failure points. "
            "At medium to high speeds, stator voltage integration and back-EMF observers track "
            "rotor angle cleanly — but near 0 RPM the signal disappears into resistive drop "
            "errors, inverter dead-time distortion, and ADC measurement noise."
        ),
        "why_it_matters": (
            "Electric traction, robotic actuators, winches, and precision gimbals all demand "
            "smooth startup torque under load without cogging or rollback. Bridging the gap "
            "between blind open-loop startup and complex high-frequency injection (HFI) remains "
            "one of the sharpest practical challenges at the boundary of embedded firmware, "
            "analog sensing, and control theory."
        ),
        "known_limitations": [
            "Back-EMF and standard flux observers collapse near zero RPM where induced voltage approaches zero.",
            "Open-loop startup acceleration cannot adapt cleanly to variable or stalled external loads.",
            "High-Frequency Injection (HFI) requires measurable magnetic saliency and introduces audible carrier noise.",
            "Stator resistance drift with temperature degrades low-speed voltage-model integration.",
        ],
        "open_questions": [
            "How cleanly can a low-cost MCU transition between HFI standstill tracking and a flux observer without torque discontinuity across varying loads?",
            "What minimal ADC sampling and current-sense noise floor is required before saturation-based tracking fails on surface-mount hobby motors?",
            "Can online stator-resistance estimation stabilize low-speed flux observation without additional thermal sensors?",
        ],
        "epistemic_status": EpistemicStatus.INTERPRETATION.value,
        "scope_level": ScopeLevel.TARGETED.value,
        "status": ProblemStatus.ACTIVE_EXPLORATION.value,
        "is_featured": True,
        "approaches": [
            {
                "name": "Flux Observer + Open-Loop Startup",
                "summary": "Integrates applied stator voltages minus resistive drops to track rotor flux, relying on blind open-loop ramp-up until rotational speed yields usable signal.",
                "maturity": "production",
                "strengths": [
                    "Lower computational cost and simpler tuning than HFI.",
                    "Available in open ecosystems including SimpleFOCDrivers and VESC variants.",
                ],
                "limitations": [
                    "Cannot hold reliable closed-loop position at true standstill.",
                    "Open-loop handoff can desync under sudden startup load.",
                ],
                "source_url": "https://docs.simplefoc.com/",
            },
            {
                "name": "High-Frequency Injection (HFI)",
                "summary": "Injects a high-frequency carrier voltage on the estimated d-axis and measures current response to detect rotor-angle-dependent inductance saliency down to 0 RPM.",
                "maturity": "active",
                "strengths": [
                    "Works down to zero speed / standstill without physical shaft encoders.",
                    "Implemented and field-tested inside VESC firmware.",
                ],
                "limitations": [
                    "Sensitive to motor saliency geometry (weak on some SPMSMs).",
                    "Adds acoustic whine, carrier losses, and strict PWM/ADC timing demands.",
                ],
                "source_url": "https://github.com/vedderb/bldc",
            },
        ],
        "references": [
            {
                "title": "VESC Motor Control Firmware (bldc)",
                "source_type": SourceType.REPO.value,
                "authors_or_org": "Benjamin Vedder / VESC Project",
                "year": None,
                "identifier": "github:vedderb/bldc",
                "url": "https://github.com/vedderb/bldc",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.VERIFIED.value,
                "note": "Primary open-source reference combining flux observers and HFI for low-speed/standstill tracking.",
            },
            {
                "title": "SimpleFOC Documentation",
                "source_type": SourceType.DOCS.value,
                "authors_or_org": "SimpleFOC Project",
                "year": None,
                "identifier": "docs:simplefoc",
                "url": "https://docs.simplefoc.com/",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.VERIFIED.value,
                "note": "Documents sensored FOC fundamentals and sensorless flux observer ecosystem via SimpleFOCDrivers.",
            },
            {
                "title": "SimpleFOC Community Forum (Sensorless & Observer Discussions)",
                "source_type": SourceType.ARTICLE.value,
                "authors_or_org": "SimpleFOC Community",
                "year": None,
                "identifier": "forum:simplefoc",
                "url": "https://community.simplefoc.com/",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.INTERPRETATION.value,
                "note": "Active practitioner notes on open-loop startup, sliding-mode observers, and HFI implementation limits.",
            },
        ],
        "experiments": [
            {
                "title": "Standstill Saliency Characterization Bench",
                "objective": "Measure whether a target BLDC motor exhibits usable d/q-axis inductance variation for HFI before writing closed-loop estimator firmware.",
                "effort_estimate": "1 weekend",
                "hardware_requirements": ["Target BLDC motor", "3-phase FOC driver board with inline current sensing", "Temporary encoder for ground truth", "Current-limited bench supply"],
                "software_requirements": ["SimpleFOC or VESC firmware toolchain", "Serial telemetry logger / Python plotting script"],
                "methodology": "Index the rotor across one electrical revolution while recording high-frequency current response against encoder ground truth across candidate carrier frequencies.",
                "success_metric": "Repeatable electrical-angle error curve showing consistent 2x saliency harmonic above ADC noise floor.",
                "risk_or_failure_mode": "Over-current tripping on low-inductance motors or thermal drift masking weak saliency.",
            },
        ],
        "signals": [
            {
                "title": "Back-EMF Observers Go Blind Near Zero RPM",
                "card_type": CardType.FRICTION.value,
                "source_url": "https://docs.simplefoc.com/",
                "content_snippet": "Standard flux observers lose rotor tracking at standstill because induced voltage drops with speed, forcing blind open-loop startup.",
                "highlight_terms": ["flux observers", "standstill", "open-loop startup"],
                "epistemic_status": EpistemicStatus.VERIFIED.value,
                "effort_tag": "core limit",
            },
            {
                "title": "VESC Open-Source HFI + Flux Observer Stack",
                "card_type": CardType.BRIDGE.value,
                "source_url": "https://github.com/vedderb/bldc",
                "content_snippet": "VESC pairs model-based flux observers with High-Frequency Injection inside open-source BLDC firmware for zero-speed saliency tracking.",
                "highlight_terms": ["VESC", "High-Frequency Injection", "zero-speed"],
                "epistemic_status": EpistemicStatus.VERIFIED.value,
                "effort_tag": "reference repo",
            },
            {
                "title": "Build a Repeatable Saliency Test Harness",
                "card_type": CardType.OPPORTUNITY.value,
                "source_url": "https://community.simplefoc.com/",
                "content_snippet": "Create a weekend test script comparing HFI carrier response against a temporary encoder to rank low-cost motors by saliency.",
                "highlight_terms": ["HFI carrier", "temporary encoder", "saliency"],
                "epistemic_status": EpistemicStatus.HYPOTHESIS.value,
                "effort_tag": "1 weekend",
            },
        ],
    },
    {
        "slug": "tinyml-sram-interpreter-overhead",
        "title": "SRAM & Interpreter Overhead in Quantized TinyML on Microcontrollers",
        "domain": "Embedded ML",
        "subdomains": ["TinyML", "Quantization", "Ahead-of-Time Compilers"],
        "statement": "Quantizing weights to INT8 shrinks Flash storage substantially, yet peak SRAM usage during microcontroller inference is frequently dominated by intermediate activation buffers, quantization metadata, and runtime interpreter overhead.",
        "background": "Typical microcontrollers provide tens to a few hundred kilobytes of volatile SRAM. Interpreter-based runtimes such as LiteRT for Microcontrollers allocate a static tensor arena holding activations, scratch buffers, and dispatch state. Compiler-driven stacks like Apache TVM / microTVM and co-design engines like MCUNet/TinyEngine take an ahead-of-time approach to eliminate runtime bookkeeping and reuse SRAM across non-overlapping layers.",
        "why_it_matters": "On battery-powered sensors and real-time controllers, exceeding internal SRAM forces either an expensive MCU upgrade, external PSRAM (hurting power and PCB routing), or smaller models that sacrifice accuracy.",
        "known_limitations": [
            "INT8 quantization reduces tensor sizes, but introduces runtime parameters (per-channel scales, zero-points, requantization buffers).",
            "Dynamic interpreter runtimes incur bookkeeping SRAM and dispatch overhead compared to statically generated C kernels.",
            "Comparing frameworks fairly across MCUs is difficult without standardized target-level memory and cycle harnesses.",
        ],
        "open_questions": [
            "For sub-256 KB SRAM targets, at what network depth does AOT static memory planning yield the largest peak-SRAM win over an interpreter?",
            "How much real-world energy/latency difference appears between scratchpad recycling and naive arena sizing on Cortex-M vs RISC-V MCUs?",
        ],
        "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
        "scope_level": ScopeLevel.TARGETED.value,
        "status": ProblemStatus.OPEN.value,
        "is_featured": True,
        "approaches": [
            {
                "name": "Static Arena Interpreter (LiteRT for Microcontrollers)",
                "summary": "Uses a pre-allocated byte array (`tensor_arena`) with op-resolvers to execute FlatBuffer models without dynamic heap allocation.",
                "maturity": "production",
                "strengths": ["Portable across MCU families without per-model C recompilation.", "Deterministic static arena avoids heap fragmentation."],
                "limitations": ["Interpreter dispatch and metadata consume scarce SRAM and Flash.", "Suboptimal cross-layer buffer reuse vs whole-graph AOT compilers."],
                "source_url": "https://arxiv.org/abs/2306.08951",
            },
            {
                "name": "System-Algorithm Co-Design & AOT Compilation (MCUNet / microTVM)",
                "summary": "Compiles the model graph ahead-of-time into bare-metal C code with static scratchpad scheduling across non-concurrent tensors.",
                "maturity": "active",
                "strengths": ["Eliminates runtime interpreter loop and dispatch table overhead.", "Co-optimizes neural architecture search with peak SRAM scheduling."],
                "limitations": ["Heavier compilation toolchain and target integration effort.", "Model updates require reflashing firmware."],
                "source_url": "https://arxiv.org/abs/2007.10319",
            },
        ],
        "references": [
            {
                "title": "MCUNet: Tiny Deep Learning on IoT Devices",
                "source_type": SourceType.PAPER.value,
                "authors_or_org": "Ji Lin, Wei-Ming Chen, Yujun Lin, John Cohn, Chuang Gan, Song Han",
                "year": 2020,
                "identifier": "arXiv:2007.10319",
                "url": "https://arxiv.org/abs/2007.10319",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "note": "Co-design framework (TinyNAS + TinyEngine) demonstrating peak-memory reductions by shrinking inference engine overhead.",
            },
            {
                "title": "MLonMCU: TinyML Benchmarking with Fast Retargeting",
                "source_type": SourceType.PAPER.value,
                "authors_or_org": "Philipp van Kempen, Rafael Stahl, Daniel Mueller-Gritschneder, Ulf Schlichtmann",
                "year": 2023,
                "identifier": "arXiv:2306.08951",
                "url": "https://arxiv.org/abs/2306.08951",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "note": "Framework-independent benchmarking methodology across embedded ML runtimes and MCU targets.",
            },
        ],
        "experiments": [
            {
                "title": "Interpreter vs AOT Peak-SRAM Delta Sweep",
                "objective": "Measure exact Flash, static SRAM, peak stack, and cycle counts for the same INT8 model compiled via interpreter vs AOT compiler.",
                "effort_estimate": "2 weeks",
                "hardware_requirements": ["Cortex-M4, RP2040, or ESP32-C3 board", "SWD/JTAG debug probe"],
                "software_requirements": ["Target GCC toolchain + linker map analyzer", "MLonMCU or reproducible build scripts"],
                "methodology": "Fix one INT8 model and identical `-O3` flags. Record `.text`, `.rodata`, `.data`, `.bss`, arena size, and watermarked stack.",
                "success_metric": "Reproducible table decomposing SRAM bytes into weights/metadata, activation peak, runtime overhead, and call stack.",
                "risk_or_failure_mode": "Mixing kernel libraries confounds interpreter vs compiler attribution.",
            },
        ],
        "signals": [
            {
                "title": "MCUNet: Tiny Deep Learning on IoT Devices",
                "card_type": CardType.DEEP_DIVE.value,
                "source_url": "https://arxiv.org/abs/2007.10319",
                "content_snippet": "Foundational co-design paper attacking microcontroller SRAM bottlenecks by pairing neural search with an ultra-lightweight inference engine.",
                "highlight_terms": ["SRAM bottlenecks", "TinyEngine", "co-design"],
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "effort_tag": "arXiv:2007.10319",
            },
            {
                "title": "MLonMCU Retargetable Benchmarking Harness",
                "card_type": CardType.BRIDGE.value,
                "source_url": "https://arxiv.org/abs/2306.08951",
                "content_snippet": "MLonMCU enables reproducible comparisons across TinyML compilers and interpreters on real embedded targets.",
                "highlight_terms": ["MLonMCU", "TinyML compilers", "reproducible"],
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "effort_tag": "arXiv:2306.08951",
            },
        ],
    },
    {
        "slug": "lora-aloha-collision-scaling",
        "title": "Packet Collision Scaling & Synchronization in Dense LoRa Networks",
        "domain": "RF & Comms",
        "subdomains": ["LoRaWAN", "Chirp Spread Spectrum", "MAC Protocols"],
        "statement": "Long airtime at high spreading factors combined with unslotted Pure-ALOHA channel access creates severe packet-collision ceilings in dense LoRa deployments — long before the RF link budget itself becomes the limiting factor.",
        "background": "Chirp Spread Spectrum (CSS) gives LoRa remarkable sensitivity and multi-kilometer range on tiny power budgets. However, standard LoRaWAN relies heavily on uncoordinated Pure-ALOHA uplink transmissions. As node density rises, overlapping transmissions degrade goodput sharply. Research explores stochastic geometry models, synchronized Slotted-ALOHA overlays, and advanced PHY/MAC collision resolution.",
        "why_it_matters": "Smart agriculture, metering, and telemetry networks want thousands of nodes per gateway without cellular power draw. Understanding the MAC/PHY boundary prevents costly field failures when a 10-node prototype scales to 500.",
        "known_limitations": [
            "Pure-ALOHA random access suffers rapidly increasing collision probability as airtime and node count grow.",
            "Time-slotted synchronization requires clock-drift management that increases node wake-up/receive energy.",
            "Higher spreading factors gain link margin at the cost of much longer channel occupancy.",
        ],
        "open_questions": [
            "Under cheap crystal drift on battery nodes, what synchronization interval maximizes net battery life per delivered packet?",
            "How gracefully do Slotted-ALOHA overlays degrade when partial populations stay on legacy Pure-ALOHA?",
        ],
        "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
        "scope_level": ScopeLevel.DEEP_RESEARCH.value,
        "status": ProblemStatus.OPEN.value,
        "is_featured": True,
        "approaches": [
            {
                "name": "Stochastic Geometry Modeling (Pure-ALOHA Baseline)",
                "summary": "Uses spatial Poisson models to quantify coverage, capture effect, and goodput scaling under unslotted LoRa transmissions.",
                "maturity": "research",
                "strengths": ["Provides analytical scaling intuition without running thousands of field nodes."],
                "limitations": ["Idealized traffic and propagation distributions diverge from real RF clutter."],
                "source_url": "https://arxiv.org/abs/1811.01886",
            },
            {
                "name": "Slotted-ALOHA Overlay on LoRaWAN",
                "summary": "Adds coarse time-slot synchronization across low-cost LoRa nodes to cut partial-overlap collisions and lift throughput.",
                "maturity": "research",
                "strengths": ["Targets the root MAC bottleneck with modest changes on top of LoRaWAN."],
                "limitations": ["Sync beacons and guard bands cost energy and airtime."],
                "source_url": "https://arxiv.org/abs/1902.09468",
            },
        ],
        "references": [
            {
                "title": "A Tutorial on Chirp Spread Spectrum for LoRaWAN: Basics and Key Advances",
                "source_type": SourceType.PAPER.value,
                "authors_or_org": "Alireza Maleki, Ha H. Nguyen, Ebrahim Bedeer, Robert Barton",
                "year": 2023,
                "identifier": "arXiv:2310.10503",
                "url": "https://arxiv.org/abs/2310.10503",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "note": "Comprehensive tutorial covering CSS modulation, detection, interference, and scalability constraints.",
            },
            {
                "title": "Slotted ALOHA on LoRaWAN - Design, Analysis, and Deployment",
                "source_type": SourceType.PAPER.value,
                "authors_or_org": "Tommaso Polonelli, Davide Brunelli, Achille Marzocchi, Luca Benini",
                "year": 2019,
                "identifier": "arXiv:1902.09468",
                "url": "https://arxiv.org/abs/1902.09468",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "note": "Addresses Pure-ALOHA collision bottlenecks via a synchronized Slotted-ALOHA overlay.",
            },
            {
                "title": "Analyzing LoRa long-range, low-power, wide-area networks using stochastic geometry",
                "source_type": SourceType.PAPER.value,
                "authors_or_org": "Bartłomiej Błaszczyszyn, Paul Mühlethaler",
                "year": 2018,
                "identifier": "arXiv:1811.01886",
                "url": "https://arxiv.org/abs/1811.01886",
                "verification_status": VerificationStatus.VERIFIED_PRIMARY.value,
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "note": "Analytical framework modeling LoRa network scaling, collisions, and goodput.",
            },
        ],
        "experiments": [
            {
                "title": "LoRa Clock-Drift Guard-Band Energy Trade-off Simulator",
                "objective": "Quantify the break-even node density where Slotted-ALOHA collision savings outweigh sync-beacon RX energy.",
                "effort_estimate": "1–2 weeks",
                "hardware_requirements": ["Optional: 2–3 SX1262/SX1276 nodes + power profiler"],
                "software_requirements": ["Python discrete-event simulator", "Radio datasheet current-draw profile"],
                "methodology": "Model Pure-ALOHA vs Slotted-ALOHA across 20 to 2,000 nodes with realistic crystal ppm drift across SF7–SF12.",
                "success_metric": "Pareto frontier showing node-density & drift regimes where slotting outperforms Pure-ALOHA.",
                "risk_or_failure_mode": "Ignoring capture effect or duty-cycle limits skews collision rates.",
            },
        ],
        "signals": [
            {
                "title": "Pure-ALOHA Collisions Cap Dense LoRa Deployments",
                "card_type": CardType.FRICTION.value,
                "source_url": "https://arxiv.org/abs/1811.01886",
                "content_snippet": "Long chirp airtime plus unslotted Pure-ALOHA access causes packet collisions to bottleneck dense LoRaWAN cells before range limits hit.",
                "highlight_terms": ["Pure-ALOHA", "packet collisions", "airtime"],
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "effort_tag": "MAC bottleneck",
            },
            {
                "title": "Tutorial on CSS Modulation & LoRaWAN Advances",
                "card_type": CardType.DEEP_DIVE.value,
                "source_url": "https://arxiv.org/abs/2310.10503",
                "content_snippet": "In-depth breakdown of Chirp Spread Spectrum fundamentals, error behavior, and open interference challenges.",
                "highlight_terms": ["Chirp Spread Spectrum", "interference", "scalability"],
                "epistemic_status": EpistemicStatus.RESEARCH_FINDING.value,
                "effort_tag": "arXiv:2310.10503",
            },
        ],
    },
    {
        "slug": "code-to-pcb-autorouting-gap",
        "title": "Declarative Code-to-PCB Workflows & Autorouting Reliability",
        "domain": "EDA & Hardware",
        "subdomains": ["PCB Design", "Hardware DSLs", "Autorouting"],
        "statement": "Software-style hardware description tools (atopile, tscircuit) unlock version control, reuse, and constraint checks for schematics — yet bridging from clean declarative netlists to manufacturable, noise-resilient physical PCB layouts remains largely manual.",
        "background": "Traditional GUI EDA workflows make schematic reuse, diffing, and automated verification clumsy. Code-to-PCB tools like atopile (declarative `.ato` files integrated with KiCad) and tscircuit (TypeScript/React electronics compiler with previews and autorouter packages) bring code ergonomics to electronics. Real physical layout still encodes return paths, thermal relief, creepage, and EMI constraints that generic autorouters often miss.",
        "why_it_matters": "Closing even part of the gap between parametric schematic code and reliable physical routing would slash hardware iteration cycles for small labs and open-hardware maintainers.",
        "known_limitations": [
            "Generic autorouters struggle with return-current integrity, EMI, and thermal zones.",
            "Diffing visual GUI PCB layouts in Git remains noisy compared to declarative netlist diffs.",
            "Code-defined schematics still require manual layout review for sensitive analog/RF blocks.",
        ],
        "open_questions": [
            "Can constraint-annotated subcircuits (buck loop area, diff-pair skew) be validated automatically before routing?",
            "Where is the practical boundary between automated routing and guided human layout for mixed-signal boards?",
        ],
        "epistemic_status": EpistemicStatus.INTERPRETATION.value,
        "scope_level": ScopeLevel.TARGETED.value,
        "status": ProblemStatus.ACTIVE_EXPLORATION.value,
        "is_featured": False,
        "approaches": [
            {
                "name": "Declarative Hardware DSL + KiCad Layout (atopile)",
                "summary": "Defines components, connections, and parametric validations in `.ato` files while handing physical layout off to KiCad.",
                "maturity": "active",
                "strengths": ["Git-friendly schematic reuse and engineering constraint checks."],
                "limitations": ["Physical layout synchronization still requires disciplined workflow boundaries."],
                "source_url": "https://github.com/atopile/atopile",
            },
            {
                "name": "TypeScript/React Electronics Compiler (tscircuit)",
                "summary": "Describes circuits programmatically in TypeScript/React with 2D/3D preview, Gerber export, and an integrated autorouter package.",
                "maturity": "active",
                "strengths": ["End-to-end programmatic pipeline familiar to software developers."],
                "limitations": ["Automated routing maturity for dense mixed-signal or RF boards remains active work."],
                "source_url": "https://github.com/tscircuit/tscircuit",
            },
            {
                "name": "External Specctra-Based Autorouting (FreeRouting)",
                "summary": "Standalone Java autorouter frequently bridged with KiCad via DSN/SES exports.",
                "maturity": "production",
                "strengths": ["Widely adopted open-source baseline for KiCad boards."],
                "limitations": ["Limited awareness of analog/RF/power-loop semantics unless heavily constrained."],
                "source_url": "https://github.com/freerouting/freerouting",
            },
        ],
        "references": [
            {"title": "atopile — Design Circuit Boards with Code", "source_type": SourceType.REPO.value, "authors_or_org": "atopile", "year": None, "identifier": "github:atopile/atopile", "url": "https://github.com/atopile/atopile", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Declarative `.ato` language for version-controlled electronics targeting KiCad."},
            {"title": "tscircuit — Electronics with TypeScript & React", "source_type": SourceType.REPO.value, "authors_or_org": "tscircuit", "year": None, "identifier": "github:tscircuit/tscircuit", "url": "https://github.com/tscircuit/tscircuit", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Programmatic circuit compilation with 2D/3D previews and manufacturing export."},
            {"title": "tscircuit-autorouter", "source_type": SourceType.REPO.value, "authors_or_org": "tscircuit", "year": None, "identifier": "github:tscircuit/tscircuit-autorouter", "url": "https://github.com/tscircuit/tscircuit-autorouter", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Open-source automated PCB routing engine accompanying tscircuit."},
            {"title": "FreeRouting", "source_type": SourceType.REPO.value, "authors_or_org": "freerouting", "year": None, "identifier": "github:freerouting/freerouting", "url": "https://github.com/freerouting/freerouting", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Established open-source autorouter commonly integrated into KiCad workflows."},
        ],
        "experiments": [
            {
                "title": "Reproducible Autorouter Benchmark on a Sensor Breakout",
                "objective": "Compare manual KiCad routing, FreeRouting, and tscircuit-autorouter on the same 2-layer MCU + I2C sensor + regulator board.",
                "effort_estimate": "1 weekend",
                "hardware_requirements": ["None required for initial DRC/geometry comparison"],
                "software_requirements": ["KiCad, FreeRouting, tscircuit CLI / autorouter"],
                "methodology": "Lock footprints and rules, route the same netlist three ways, log DRC violations, via count, trace length, and regulator loop area.",
                "success_metric": "Objective failure-mode catalog showing which constraint classes pass or break per router.",
                "risk_or_failure_mode": "Placement sensitivity can overwhelm router differences unless footprints are fixed.",
            },
        ],
        "signals": [
            {"title": "atopile + KiCad: Version-Controlled Schematics", "card_type": CardType.BRIDGE.value, "source_url": "https://github.com/atopile/atopile", "content_snippet": "Declarative .ato hardware descriptions bring software-style reuse and constraint validation into KiCad PCB workflows.", "highlight_terms": ["atopile", ".ato", "KiCad"], "epistemic_status": EpistemicStatus.VERIFIED.value, "effort_tag": "open EDA"},
            {"title": "Benchmark Code-to-PCB Routers on Mixed-Signal Boards", "card_type": CardType.OPPORTUNITY.value, "source_url": "https://github.com/tscircuit/tscircuit-autorouter", "content_snippet": "Compare FreeRouting and tscircuit-autorouter on identical MCU+sensor placements to catalog real EMI and via-count failures.", "highlight_terms": ["FreeRouting", "tscircuit-autorouter", "failure catalog"], "epistemic_status": EpistemicStatus.HYPOTHESIS.value, "effort_tag": "1 weekend"},
        ],
    },
    {
        "slug": "open-logic-analyzer-decoding-limits",
        "title": "High-Rate Protocol Decoding & Export Limits in Open Logic Analyzers",
        "domain": "Instrumentation",
        "subdomains": ["sigrok", "PulseView", "Protocol Decoders"],
        "statement": "sigrok and PulseView democratized hardware debugging with 130+ open protocol decoders, but Python-based streaming decoders, UI-coupled annotations (`OUTPUT_ANN`), and picosecond/hierarchy limitations constrain high-rate captures and automated pipelines.",
        "background": "Because `libsigrokdecode` decoders run in Python via a chunked streaming API (API v3), authoring custom decoders is approachable. Automated HIL testing and HDL simulation inspection expose friction between visual annotation output (`OUTPUT_ANN`) and machine-readable binary/Python output.",
        "why_it_matters": "Fixing the boundary between capture, decoding, and scripted assertions unlocks CI-style hardware validation on inexpensive benches.",
        "known_limitations": [
            "Python decoding overhead bottlenecks heavy high-sample-rate captures.",
            "OUTPUT_ANN annotations are strictly for human display, making CLI text scraping brittle.",
            "sigrok struggles with picosecond/femtosecond HDL simulation VCD timestamps.",
        ],
        "open_questions": [
            "Which widely used decoders omit structured OUTPUT_BINARY / OUTPUT_PYTHON exports needed for regression tests?",
            "Could a schema-typed binary output wrapper turn sigrok-cli captures into deterministic pytest fixtures?",
        ],
        "epistemic_status": EpistemicStatus.VERIFIED.value,
        "scope_level": ScopeLevel.WEEKEND.value,
        "status": ProblemStatus.OPEN.value,
        "is_featured": False,
        "approaches": [
            {
                "name": "Python Streaming Decoders (`libsigrokdecode` API v3)",
                "summary": "Processes sample chunks inside embedded Python decoders supporting OUTPUT_ANN, OUTPUT_BINARY, and OUTPUT_PYTHON outputs.",
                "maturity": "production",
                "strengths": ["130+ standard decoders across affordable USB analyzers."],
                "limitations": ["Throughput bottlenecks on dense high-rate captures."],
                "source_url": "https://sigrok.org/wiki/Protocol_decoders",
            },
        ],
        "references": [
            {"title": "sigrok Official GitHub Mirrors", "source_type": SourceType.REPO.value, "authors_or_org": "sigrokproject", "year": None, "identifier": "github:sigrokproject", "url": "https://github.com/sigrokproject", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Read-only official mirrors for libsigrok, libsigrokdecode, pulseview, and sigrok-cli."},
            {"title": "sigrok Protocol Decoders Wiki", "source_type": SourceType.DOCS.value, "authors_or_org": "sigrok", "year": None, "identifier": "wiki:sigrok-pd", "url": "https://sigrok.org/wiki/Protocol_decoders", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Catalog of 130+ supported protocol decoders and decoder API conventions."},
        ],
        "experiments": [
            {
                "title": "Structured Bus-Capture Assertion Wrapper",
                "objective": "Wrap a sigrok `OUTPUT_BINARY` or `OUTPUT_PYTHON` stream into deterministic JSONL fixtures for firmware bus tests.",
                "effort_estimate": "1 weekend",
                "hardware_requirements": ["Inexpensive 8-channel USB logic analyzer + SPI/I2C target"],
                "software_requirements": ["sigrok-cli, libsigrokdecode, Python 3"],
                "methodology": "Capture repeated SPI/I2C transactions at rising sample rates, emit structured frames without text scraping, profile decode wall time.",
                "success_metric": "Zero-scrape JSONL output plus decode throughput curve across sample rates.",
                "risk_or_failure_mode": "Official sigrok.org hosting sees intermittent downtime; use GitHub mirrors for source.",
            },
        ],
        "signals": [
            {"title": "OUTPUT_ANN Isn't Built for Scripted Parsing", "card_type": CardType.FRICTION.value, "source_url": "https://github.com/sigrokproject", "content_snippet": "PulseView annotation text breaks brittle awk/sed parsers, while Python streaming decoders bottleneck on dense high-rate captures.", "highlight_terms": ["OUTPUT_ANN", "streaming decoders", "high-rate"], "epistemic_status": EpistemicStatus.VERIFIED.value, "effort_tag": "tooling gap"},
        ],
    },
    {
        "slug": "observable-bare-metal-debug-and-open-fpga",
        "title": "Low-Overhead Observability & Open Toolchains for Embedded + FPGA",
        "domain": "Systems & Tooling",
        "subdomains": ["Embedded Rust", "RTT/defmt", "Open-Source FPGA"],
        "statement": "Traditional UART `printf` logging perturbs real-time timing and bloats Flash on constrained MCUs, while proprietary FPGA toolchains lock iteration behind opaque GUIs. Open stacks (`probe-rs` + `defmt`, `Yosys` + `nextpnr`) expose reproducible CLI alternatives with frontiers left in cross-domain tracing.",
        "background": "In embedded Rust, `probe-rs` paired with `rtt-target` and `defmt` offloads string formatting to the host PC over SWD/JTAG memory rings. On programmable logic, YosysHQ's `Yosys` and `nextpnr` replace closed vendor pipelines for supported FPGA families.",
        "why_it_matters": "Composing open CLI toolchains makes mixed MCU + FPGA systems reproducible, scriptable, and testable like modern software.",
        "known_limitations": [
            "Open FPGA P&R covers selected device families and lags proprietary support on newest silicon.",
            "Deferred formatting (`defmt`) requires matching ELF symbol tables from the exact flashed build.",
            "Correlating RTT packets with external FPGA logic traces still relies on ad-hoc GPIO trigger pins.",
        ],
        "open_questions": [
            "How cleanly can hardware cycle counters, RTT `defmt` packets, and `sigrok` captures share one monotonic timeline?",
            "What minimal formal assertions in Yosys prevent common MCU↔FPGA bus-handshake bugs pre-synthesis?",
        ],
        "epistemic_status": EpistemicStatus.INTERPRETATION.value,
        "scope_level": ScopeLevel.TARGETED.value,
        "status": ProblemStatus.OPEN.value,
        "is_featured": False,
        "approaches": [
            {
                "name": "Deferred Formatting over RTT (`probe-rs` + `defmt`)",
                "summary": "Emits compact indexed log frames into a target RAM ring buffer; host reconstructs strings using ELF metadata.",
                "maturity": "production",
                "strengths": ["Dramatically lower Flash footprint and CPU latency than on-target printf."],
                "limitations": ["Requires exact ELF match; ring buffer drops if host polls too slowly."],
                "source_url": "https://github.com/probe-rs/probe-rs",
            },
            {
                "name": "Open-Source RTL Synthesis & P&R (`Yosys` + `nextpnr`)",
                "summary": "Scriptable, vendor-neutral RTL synthesis and timing-driven FPGA place-and-route toolchain.",
                "maturity": "production",
                "strengths": ["Fast, headless, CI-friendly open builds."],
                "limitations": ["Device support focuses on documented/reverse-engineered architectures."],
                "source_url": "https://github.com/YosysHQ/nextpnr",
            },
        ],
        "references": [
            {"title": "probe-rs — Embedded Debugging Toolkit", "source_type": SourceType.REPO.value, "authors_or_org": "probe-rs", "year": None, "identifier": "github:probe-rs/probe-rs", "url": "https://github.com/probe-rs/probe-rs", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Flashing and debugging toolkit for ARM, RISC-V, and Xtensa targets."},
            {"title": "rtt-target — Target-side RTT I/O Protocol", "source_type": SourceType.REPO.value, "authors_or_org": "probe-rs", "year": None, "identifier": "github:probe-rs/rtt-target", "url": "https://github.com/probe-rs/rtt-target", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Target-side Real-Time Transfer ring buffers with defmt/log integration."},
            {"title": "defmt — Deferred Formatting Logging Framework", "source_type": SourceType.REPO.value, "authors_or_org": "knurling-rs", "year": None, "identifier": "github:knurling-rs/defmt", "url": "https://github.com/knurling-rs/defmt", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Offloads string formatting from constrained MCUs to the host decoder."},
            {"title": "Yosys Open Synthesis Suite", "source_type": SourceType.REPO.value, "authors_or_org": "YosysHQ", "year": None, "identifier": "github:YosysHQ/yosys", "url": "https://github.com/YosysHQ/yosys", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Open-source RTL synthesis framework."},
            {"title": "nextpnr — Portable FPGA Place and Route", "source_type": SourceType.REPO.value, "authors_or_org": "YosysHQ", "year": None, "identifier": "github:YosysHQ/nextpnr", "url": "https://github.com/YosysHQ/nextpnr", "verification_status": VerificationStatus.VERIFIED_PRIMARY.value, "epistemic_status": EpistemicStatus.VERIFIED.value, "note": "Vendor-neutral, timing-driven FPGA place-and-route tool."},
        ],
        "experiments": [
            {
                "title": "UART printf vs RTT+defmt Interrupt-Latency Measurement",
                "objective": "Measure perturbation of a 20 kHz control-loop ISR when logging state variables over UART vs RTT+defmt.",
                "effort_estimate": "1 weekend",
                "hardware_requirements": ["ARM Cortex-M or RISC-V MCU + SWD/JTAG probe", "Logic analyzer watching toggled GPIO"],
                "software_requirements": ["Rust embedded toolchain, probe-rs, defmt, rtt-target"],
                "methodology": "Toggle GPIO at ISR entry/exit while logging identical telemetry over blocking UART, buffered UART, and RTT+defmt.",
                "success_metric": "Worst-case and p99 ISR jitter comparison across all three logging paths.",
                "risk_or_failure_mode": "RTT blocking mode stalls ISR when disconnected; test non-blocking drop mode explicitly.",
            },
        ],
        "signals": [
            {"title": "probe-rs + defmt Offloads Logging off the MCU", "card_type": CardType.BRIDGE.value, "source_url": "https://github.com/probe-rs/probe-rs", "content_snippet": "Deferred formatting over RTT shrinks Flash and cuts logging overhead across ARM, RISC-V, and Xtensa targets.", "highlight_terms": ["probe-rs", "defmt", "RTT"], "epistemic_status": EpistemicStatus.VERIFIED.value, "effort_tag": "open tooling"},
            {"title": "Yosys + nextpnr: Headless Open FPGA Builds", "card_type": CardType.BRIDGE.value, "source_url": "https://github.com/YosysHQ/nextpnr", "content_snippet": "YosysHQ pairs RTL synthesis with timing-driven place and route for scriptable, vendor-neutral FPGA iteration.", "highlight_terms": ["Yosys", "nextpnr", "timing-driven"], "epistemic_status": EpistemicStatus.VERIFIED.value, "effort_tag": "open silicon"},
        ],
    },
]

CONNECTIONS_SEED = [
    ("tinyml-sram-interpreter-overhead", "observable-bare-metal-debug-and-open-fpga", RelationshipType.ENABLES.value, "Zero-overhead telemetry (RTT + defmt) lets engineers profile TinyML ISR latency and stack watermarks inside tight SRAM budgets.", "Low-overhead MCU profiling"),
    ("sensorless-foc-low-speed", "observable-bare-metal-debug-and-open-fpga", RelationshipType.SHARES_CONSTRAINT.value, "Both motor-control PWM loops and deferred-formatting loggers require non-blocking, deterministic real-time timing.", "Deterministic real-time timing"),
    ("open-logic-analyzer-decoding-limits", "observable-bare-metal-debug-and-open-fpga", RelationshipType.SHARES_CONSTRAINT.value, "Aligning software RTT logs with external bus/GPIO logic captures is essential for debugging real MCU↔FPGA interfaces.", "Hardware/software trace correlation"),
    ("code-to-pcb-autorouting-gap", "lora-aloha-collision-scaling", RelationshipType.SHARES_CONSTRAINT.value, "Low-power wireless nodes combine RF layout sensitivity with strict MAC energy budgets — layout mistakes hurt real link margin.", "Physical RF & power constraints"),
    ("sensorless-foc-low-speed", "tinyml-sram-interpreter-overhead", RelationshipType.CONTRASTS_APPROACH.value, "Control engineers compare analytical state observers (flux/HFI) against learned estimators under tight MCU RAM/cycle ceilings.", "Analytical vs learned on-MCU estimation"),
    ("lora-aloha-collision-scaling", "open-logic-analyzer-decoding-limits", RelationshipType.FEEDS_INTO.value, "Characterizing radio wake-up timing, SPI register traffic, and guard bands benefits from scriptable logic-analyzer captures.", "Protocol timing verification"),
]

ACHIEVEMENTS_SEED = [
    {"code": "first_signal", "title": "First Spark", "description": "Reached 50 XP through verified contributions to GripC0re.", "category": "milestone", "criteria_type": "xp_total", "criteria_threshold": 50, "xp_bonus": 15, "gp_bonus": 10},
    {"code": "bench_documenter", "title": "Bench Documenter", "description": "Had your first engineering investigation approved by moderators.", "category": "contribution", "criteria_type": "approved_investigations", "criteria_threshold": 1, "xp_bonus": 50, "gp_bonus": 25},
    {"code": "source_verifier", "title": "Primary Source Sleuth", "description": "Submitted 2 references verified as primary sources.", "category": "rigor", "criteria_type": "verified_refs", "criteria_threshold": 2, "xp_bonus": 40, "gp_bonus": 20},
    {"code": "peer_reviewer", "title": "Rigorous Reviewer", "description": "Completed 3 technical peer reviews on community investigations.", "category": "community", "criteria_type": "reviews", "criteria_threshold": 3, "xp_bonus": 45, "gp_bonus": 20},
    {"code": "quest_finisher", "title": "Quest Complete", "description": "Completed your first curated engineering quest.", "category": "quest", "criteria_type": "quests_done", "criteria_threshold": 1, "xp_bonus": 60, "gp_bonus": 30},
]

QUESTS_SEED = [
    {
        "slug": "verify-foc-saliency-sweep",
        "title": "Document a Motor Standstill Saliency Test",
        "description": "Measure d/q-axis inductance variation on a real BLDC motor or analyze an open-source HFI log to clarify zero-speed tracking limits.",
        "domain": "Power & Control",
        "difficulty": "intermediate",
        "requirements": "Provide a reproducible methodology, instrumentation details, raw observation summary, and failure modes.",
        "verification_condition": "Moderator confirms reproducible steps and honest epistemic labeling with zero fabricated numbers.",
        "xp_reward": 180,
        "gp_reward": 75,
        "is_seasonal": True,
        "deadline_label": "Season 01",
    },
    {
        "slug": "tinyml-sram-map-audit",
        "title": "Audit Peak SRAM Breakdown of an INT8 MCU Model",
        "description": "Compile a small INT8 model and publish the linker-map breakdown separating weights, arena, runtime metadata, and stack.",
        "domain": "Embedded ML",
        "difficulty": "beginner",
        "requirements": "Link to a public build log, repo, or gist showing exact compiler flags and target MCU.",
        "verification_condition": "Artifact must list exact MCU part, runtime version, and optimization flags.",
        "xp_reward": 120,
        "gp_reward": 50,
        "is_seasonal": False,
        "deadline_label": None,
    },
    {
        "slug": "autorouter-drc-compare",
        "title": "Compare Two Open-Source PCB Autorouters",
        "description": "Route the same 2-layer sensor breakout placement with FreeRouting and tscircuit-autorouter and document DRC/via/loop-area trade-offs.",
        "domain": "EDA & Hardware",
        "difficulty": "intermediate",
        "requirements": "Identical locked footprints and design rules across both runs, plus honest list of routing failures.",
        "verification_condition": "Moderator verifies side-by-side metrics link and reproducible netlist/design files.",
        "xp_reward": 160,
        "gp_reward": 65,
        "is_seasonal": True,
        "deadline_label": "Season 01",
    },
]

REWARDS_SEED = [
    {"slug": "badge-founding-fellow", "title": "Founding Lab Fellow Profile Frame", "description": "Permanent cosmetic badge honoring early GripC0re investigators on your public profile.", "category": "cosmetic", "gp_cost": 50, "stock": None},
    {"slug": "resource-reading-pack", "title": "Curated Primary-Source Reading Pack", "description": "Exportable BibTeX + structured summary dossier covering core open-hardware papers.", "category": "resource", "gp_cost": 75, "stock": None},
    {"slug": "feature-priority-review", "title": "Priority Investigation Review Slot", "description": "Move one submitted engineering investigation to the top of the moderator review queue.", "category": "feature", "gp_cost": 120, "stock": 25},
    {"slug": "event-office-hours", "title": "Seasonal Hardware/Systems Review Call", "description": "Seat in a small seasonal community teardown session reviewing real prototypes and benchmarks.", "category": "event", "gp_cost": 250, "stock": 10},
]


def seed_database(session: Session) -> dict[str, int]:
    stats = {"problems": 0, "references": 0, "experiments": 0, "signals": 0, "connections": 0, "achievements": 0, "quests": 0, "rewards": 0, "trays": 0}

    slug_to_problem = {p.slug: p for p in session.exec(select(EngineeringProblem)).all()}
    for entry in PROBLEMS_SEED:
        slug = entry["slug"]
        if slug in slug_to_problem:
            continue
        problem = EngineeringProblem(
            slug=slug,
            title=entry["title"],
            domain=entry["domain"],
            subdomains=entry["subdomains"],
            statement=entry["statement"],
            background=entry["background"],
            why_it_matters=entry["why_it_matters"],
            known_limitations=entry["known_limitations"],
            open_questions=entry["open_questions"],
            epistemic_status=entry["epistemic_status"],
            scope_level=entry["scope_level"],
            status=entry["status"],
            is_featured=entry["is_featured"],
        )
        session.add(problem)
        session.flush()
        slug_to_problem[slug] = problem
        stats["problems"] += 1

        for ap in entry.get("approaches", []):
            session.add(ProblemApproach(problem_id=problem.id, **ap))
        for ref in entry.get("references", []):
            session.add(ResearchReference(problem_id=problem.id, **ref))
            stats["references"] += 1
        for exp in entry.get("experiments", []):
            session.add(ExperimentPath(problem_id=problem.id, **exp))
            stats["experiments"] += 1
        for sig in entry.get("signals", []):
            session.add(FeedItem(problem_id=problem.id, domain=entry["domain"], **sig))
            stats["signals"] += 1

    session.flush()

    existing_edges = {(c.source_problem_id, c.target_problem_id, c.relationship_type) for c in session.exec(select(ProblemConnection)).all()}
    for src_slug, dst_slug, rel_type, rationale, concept in CONNECTIONS_SEED:
        src, dst = slug_to_problem.get(src_slug), slug_to_problem.get(dst_slug)
        if not src or not dst or (src.id, dst.id, rel_type) in existing_edges:
            continue
        session.add(ProblemConnection(source_problem_id=src.id, target_problem_id=dst.id, relationship_type=rel_type, rationale=rationale, shared_concept=concept))
        stats["connections"] += 1

    existing_ach = {a.code for a in session.exec(select(Achievement)).all()}
    for ach in ACHIEVEMENTS_SEED:
        if ach["code"] not in existing_ach:
            session.add(Achievement(**ach))
            stats["achievements"] += 1

    existing_quests = {q.slug for q in session.exec(select(Quest)).all()}
    for q in QUESTS_SEED:
        if q["slug"] not in existing_quests:
            session.add(Quest(**q, status=QuestStatus.ACTIVE.value))
            stats["quests"] += 1

    existing_rewards = {r.slug for r in session.exec(select(RewardItem)).all()}
    for r in REWARDS_SEED:
        if r["slug"] not in existing_rewards:
            session.add(RewardItem(**r))
            stats["rewards"] += 1

    if not session.exec(select(Tray)).first():
        first_user = session.exec(select(User)).first()
        starter = Tray(
            name="Weekend Bench",
            description="Scoped experiments worth testing on real hardware or small simulators.",
            user_id=first_user.id if first_user else None,
        )
        session.add(starter)
        session.flush()
        stats["trays"] += 1
        for s_slug, note in [
            ("sensorless-foc-low-speed", "Start with saliency check before tuning HFI carrier frequency."),
            ("observable-bare-metal-debug-and-open-fpga", "Compare blocking UART vs RTT+defmt ISR pulse widths."),
        ]:
            if s_slug in slug_to_problem:
                session.add(TrayItem(tray_id=starter.id, problem_id=slug_to_problem[s_slug].id, note=note))

    session.commit()
    return stats
