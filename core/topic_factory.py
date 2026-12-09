"""Autonomous Topic Catalog & Multi-Archetype 3D Short Generator (quality_gate & competitor_vault aware)."""
import json
import os
import sys

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(CORE_DIR)
PROJECTS_DIR = os.path.join(WORKSPACE, "projects")

sys.path.insert(0, CORE_DIR)
from hdr_presets import write_studio_hdr  # noqa: E402
from vault import load_vault, prioritize_topic_candidates  # noqa: E402

VOICE_POOL = ["am_adam", "am_echo", "af_bella", "af_heart", "bf_emma"]

AESTHETIC_PALETTES = [
    {
        "name": "Dark Slate Industrial",
        "bg": ("#242e3b", "#131922", "#090d12"),
        "acc1": "#38bdf8",
        "acc2": "#ff6b3d",
        "hud": "#ff6b3d",
        "badge": "#6ee7b7",
        "frame": "#cbd5e1",
        "glass": "#aab8cc",
        "key_color": "0xfff4e2",
        "rim_color": "0x7dd3fc",
        "tag": "SLATE INDUSTRIAL",
    },
    {
        "name": "Cybernetic Cleanroom",
        "bg": ("#163340", "#0c1e27", "#050d12"),
        "acc1": "#22d3ee",
        "acc2": "#34d399",
        "hud": "#22d3ee",
        "badge": "#a7f3d0",
        "frame": "#e2f1f8",
        "glass": "#93c5fd",
        "key_color": "0xf4fcff",
        "rim_color": "0x34d399",
        "tag": "CYBER CLEANROOM",
    },
    {
        "name": "Monochrome Blueprint",
        "bg": ("#0f2744", "#08172b", "#030a14"),
        "acc1": "#e0f2fe",
        "acc2": "#38bdf8",
        "hud": "#38bdf8",
        "badge": "#bae6fd",
        "frame": "#f1f5f9",
        "glass": "#7dd3fc",
        "key_color": "0xf8fbff",
        "rim_color": "0x60a5fa",
        "tag": "MONO BLUEPRINT",
    },
    {
        "name": "Macro Obsidian Studio",
        "bg": ("#241f1c", "#14110f", "#070605"),
        "acc1": "#f6be45",
        "acc2": "#fb923c",
        "hud": "#f6be45",
        "badge": "#fde68a",
        "frame": "#d6c5b3",
        "glass": "#e7d3b8",
        "key_color": "0xffe7c4",
        "rim_color": "0x93c5fd",
        "tag": "OBSIDIAN MACRO",
    },
]

SCRIPT_ARCHETYPES = {
    "failure_stress_test": {
        "label": "Failure/Stress-Test",
        "hook_pattern": "Why this snaps under pressure...",
    },
    "impossible_mechanism": {
        "label": "Impossible Mechanism",
        "hook_pattern": "How this turns rotation into a straight line...",
    },
    "historical_micro_teardown": {
        "label": "Historical Micro-Teardown",
        "hook_pattern": "The 19th-century latch that changed...",
    },
    "everyday_engineering": {
        "label": "Everyday Engineering",
        "hook_pattern": "What actually happens inside your lock...",
    },
}

PACING_PROFILES = {
    "low": {"name": "crisp_fast", "speed": 1.12, "gap_hook": 0.48, "gap": 0.18, "tail": 0.12, "bpm": 132},
    "medium": {"name": "balanced_mid", "speed": 1.07, "gap_hook": 0.52, "gap": 0.24, "tail": 0.14, "bpm": 126},
    "high": {"name": "deep_breakdown", "speed": 1.00, "gap_hook": 0.56, "gap": 0.34, "tail": 0.18, "bpm": 120},
}

# 12 distinct everyday consumer paradox blueprints (all non-overlapping vs existing vault principles)
TOPIC_BLUEPRINTS = [
    {
        "slug": "camera-lens-iris-aperture",
        "title": "How Camera Rings Shrink Light Holes Smoothly Without Gaps! 📷⚙️",
        "core_principle": "slotted_pin_ring_iris_blade_pivots",
        "domain": "consumer_optics_mechanics",
        "narrative_archetype": "impossible_mechanism",
        "complexity": "medium",
        "hook_angle": "Twisting one outer ring slides curved blades smoothly around pins to form a shrinking circular hole",
        "description": "Inside any camera lens sits a circle of thin curved blades riding in spiral slots. Twist the ring once and every blade pivots together to resize the light hole cleanly! #Engineering #Photography #Shorts",
        "tags": ["camera", "lens", "optics", "engineering", "physics", "mechanics", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "iris_blades",
        "palette": ("#2b3748", "#171d27", "#0c1016", "#38bdf8", "#ff6b3d"),
        "lines": [
            {"id": "l1", "text": "One ring shrinks lens holes!"},
            {"id": "l2", "text": "You would think one thick rubber band squeezes glass inside lenses."},
            {"id": "l3", "text": "Look behind that lens cap. Eight thin blades overlap in rings."},
            {"id": "l4", "text": "Every blade pins into a spiral groove on one brass collar."},
            {"id": "l5", "text": "Turn that collar slightly and all blades pinch together showing how"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "SPIRAL RING · SMOOTH HOLE"),
            "c2": ("02", "NO RUBBER", "MYTH", "METAL BLADES ONLY INSIDE"),
            "c3": ("03", "8 BLADES", "PIN RING", "OVERLAPPING LEAF CIRCLE"),
            "c4": ("04", "SPIRAL SLOT", "PIVOT CAM", "ROTATION PULLS PINS IN"),
            "c5": ("05", "TIGHT IRIS", "EVEN CIRCLE", "ROUND HOLE AT ANY SIZE"),
            "d1": "8 OVERLAPPING BLADES",
            "d2": "SYNCHRONIZED PIN SLOTS",
            "stat": ("IRIS OPEN WIDE", "BLADES PIVOTING IN", "ROUND HOLE LOCKED"),
        },
    },
    {
        "slug": "key-pin-tumbler-shear-line",
        "title": "How Tiny Brass Pins Keep Every Wrong Key Frozen Solid! 🔑⚙️",
        "core_principle": "split_pin_stack_brass_shear_line_alignment",
        "domain": "everyday_lock_mechanics",
        "narrative_archetype": "failure_stress_test",
        "complexity": "high",
        "hook_angle": "Split two-piece brass pins pushed by tiny springs block the cylinder unless every notch lines up along one shear crack",
        "description": "Why won't a wrong key turn an inch inside your front door? Each slot holds two stacked brass pins pushed down by coil springs until the exact cuts match the shear line! #Engineering #Locks #Shorts",
        "tags": ["lock", "keys", "engineering", "physics", "security", "mechanics", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "pin_tumbler",
        "palette": ("#3a342c", "#201c18", "#100e0c", "#f6be45", "#ff6b3d"),
        "lines": [
            {"id": "l1", "text": "Wrong keys jam locks!"},
            {"id": "l2", "text": "You would think one lever reads the whole metal blade shape."},
            {"id": "l3", "text": "Look inside the brass core. Five stacked pins cross the seam."},
            {"id": "l4", "text": "Top springs shove every pin stack across that spinning crack."},
            {"id": "l5", "text": "Every missing groove leaves upper metal pins locked across seams proving why"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "5 SPLIT PINS · 1 SEAM"),
            "c2": ("02", "NO CHIP", "MYTH", "PURE MECHANICAL PIN STACK"),
            "c3": ("03", "SPLIT STACK", "KEY + DRIVER", "TWO PINS PER CHAMBER"),
            "c4": ("04", "SHEAR LINE", "EXACT HEIGHT", "TEETH LEVEL EVERY GAP"),
            "c5": ("05", "PLUG FREE", "SMOOTH TURN", "CORE SPINS CLEAN OPEN"),
            "d1": "FIVE SPLIT PIN CHAMBERS",
            "d2": "ALIGNED SHEAR CRACK",
            "stat": ("SHEAR LINE BLOCKED", "KEY LEVELING PINS", "CORE FREE TO SPIN"),
        },
    },
    {
        "slug": "pop-up-toaster-electromagnet",
        "title": "How Toasters Know When to Pop Toast Up With Electromagnets! 🍞⚡",
        "core_principle": "tray_solenoid_coil_spring_latch_release",
        "domain": "kitchen_appliances_physics",
        "narrative_archetype": "historical_micro_teardown",
        "complexity": "low",
        "hook_angle": "Pushing toast down closes a heater circuit that energizes a bottom electromagnet coil holding the tray until power cuts",
        "description": "Old pop-up toasters don't hold your bread down with hooks—pressing the handle powers a copper electromagnet coil that grabs a steel plate until time runs out! #Engineering #Kitchen #Shorts",
        "tags": ["toaster", "kitchen", "engineering", "physics", "magnet", "appliances", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "toaster_carriage",
        "palette": ("#422f2a", "#241917", "#120c0b", "#ff6b3d", "#f6be45"),
        "lines": [
            {"id": "l1", "text": "That vintage coil holds your toast!"},
            {"id": "l2", "text": "You would think plastic hooks hold your metal toast lever down."},
            {"id": "l3", "text": "Look under the metal tray. One copper coil sits beneath steel."},
            {"id": "l4", "text": "Heater power turns that wire coil into one strong magnet."},
            {"id": "l5", "text": "When timers stop power, coiled springs snap bread straight up proving how"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "NO HOOKS · MAGNET HOLD"),
            "c2": ("02", "NO LATCH", "MYTH", "LEVER HELD ELECTRICALLY"),
            "c3": ("03", "COIL BASE", "WIRE MAGNET", "ACTIVE ONLY WHILE HEATING"),
            "c4": ("04", "GRAB PLATE", "DOWN PULL", "HOLDS STEEL RACK TIGHT"),
            "c5": ("05", "COIL OFF", "SPRING POP", "CUTOFF FIRES TOAST UP"),
            "d1": "COPPER COIL & STEEL RACK",
            "d2": "POWER CUT RELEASES RACK",
            "stat": ("MAGNET HOLDING DOWN", "HEATING WIRE GLOWING", "POWER OFF · POPPED UP"),
        },
    },
    {
        "slug": "car-speedometer-eddy-current-cup",
        "title": "How Car Needles Measure Wheel Speed Without Touching! 🚗🧲",
        "core_principle": "spinning_magnet_eddy_current_aluminum_cup_drag",
        "domain": "consumer_automotive_instruments",
        "narrative_archetype": "everyday_engineering",
        "complexity": "medium",
        "hook_angle": "A spinning cable magnet drags an aluminum speed cup smoothly via eddy currents without any physical contact",
        "description": "Inside classic speedometers, the spinning wheel cable never touches the needle! A spinning magnet creates swirling eddy currents in an aluminum cup that twist the needle gently against a hairspring! #Engineering #Cars #Shorts",
        "tags": ["cars", "speedometer", "engineering", "physics", "magnet", "automotive", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "eddy_cup",
        "palette": ("#2c3844", "#171f27", "#0b1015", "#38bdf8", "#f6be45"),
        "lines": [
            {"id": "l1", "text": "A magnet turns car dials!"},
            {"id": "l2", "text": "You would think gears twist dash needles right around."},
            {"id": "l3", "text": "Look inside that dial gauge. One magnet spins inside aluminum."},
            {"id": "l4", "text": "Spinning magnets pull tiny currents inside that cup."},
            {"id": "l5", "text": "Smooth drag pulls your pointer up until springs hold steady."},
        ],
        "meta": {
            "c1": ("01", "GO", "", "ZERO CONTACT · SMOOTH READ"),
            "c2": ("02", "NO GEARS", "MYTH", "NEEDLE NEVER TOUCHES SHAFT"),
            "c3": ("03", "AIR GAP", "MAGNET CORE", "BAR SPINS IN ALUMINUM CUP"),
            "c4": ("04", "EDDY DRAG", "SWIRL FORCE", "FAST SPIN PULLS HARDER"),
            "c5": ("05", "BALANCED", "STEADY MPH", "HAIRSPRING SETS DIAL ANGLE"),
            "d1": "NON-CONTACT AIR GAP",
            "d2": "MAGNET DRAGS CUP",
            "stat": ("SPINNING INSIDE GAP", "MAGNETIC DRAG RISING", "NEEDLE HELD STEADY"),
        },
    },
    {
        "slug": "windshield-wiper-four-bar-crank",
        "title": "How Car Wipers Sweep Back and Forth From a One-Way Motor! 🌧️🚗",
        "core_principle": "continuous_rotary_crank_rocker_four_bar_linkage",
        "domain": "consumer_automotive_drivetrain",
        "narrative_archetype": "impossible_mechanism",
        "complexity": "medium",
        "hook_angle": "A continuous spinning electric motor drives an offset crank link so wiper blades oscillate back and forth smoothly",
        "description": "Your car wiper motor never switches direction—it spins forward nonstop in circles! An offset crank arm and pushrod linkage convert constant circles into rhythmic back-and-forth sweeps. #Engineering #Cars #Shorts",
        "tags": ["cars", "wipers", "engineering", "mechanics", "linkage", "automotive", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "four_bar_wiper",
        "palette": ("#2a3a3f", "#172125", "#0c1214", "#38bdf8", "#ff6b3d"),
        "lines": [
            {"id": "l1", "text": "Front wipers move two ways!"},
            {"id": "l2", "text": "You would think motors flip backward on every wet windshield wipe."},
            {"id": "l3", "text": "Look under the hood trim. A small motor turns continuously forward."},
            {"id": "l4", "text": "One spinning pin pushes a rigid steel rod side to side."},
            {"id": "l5", "text": "Pure motor circles drive clean back and forth sweeps all day."},
        ],
        "meta": {
            "c1": ("01", "GO", "", "1-WAY MOTOR · 2-WAY SWEEP"),
            "c2": ("02", "NO REVERSE", "MYTH", "MOTOR SPINS CONTINUOUSLY"),
            "c3": ("03", "CRANK PIN", "4-BAR LINK", "OFFSET ARM ON MOTOR WHEEL"),
            "c4": ("04", "PUSH ROD", "ROCKER SWING", "HALF TURN PUSHES LEFT/RIGHT"),
            "c5": ("05", "NONSTOP", "CLEAN ARC", "SMOOTH REVERSAL AT ENDS"),
            "d1": "OFFSET CRANK & PUSHROD",
            "d2": "CIRCLE TO ROCKING SWEEP",
            "stat": ("CONTINUOUS MOTOR SPIN", "CRANK PUSHING LINKAGE", "BLADE SWEEPING SMOOTH"),
        },
    },
    {
        "slug": "torque-wrench-toggle-click-joint",
        "title": "Why Torque Wrenches Snap Loudly at the Exact Bolt Tightness! 🔧💥",
        "core_principle": "spring_preloaded_tilting_toggle_block_slip",
        "domain": "consumer_automotive_tools",
        "narrative_archetype": "failure_stress_test",
        "complexity": "low",
        "hook_angle": "A spring-compressed tilting cube inside the wrench handle snaps sideways against the wall the instant bolt torque hits target",
        "description": "Click torque wrenches have no electronics inside—turning the handle squeezes a coil spring against a small tilting pivot block that snaps sideways into the steel tube with an unmistakable click! #Engineering #Tools #Shorts",
        "tags": ["wrench", "tools", "engineering", "mechanics", "cars", "physics", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "toggle_click",
        "palette": ("#353a44", "#1d2028", "#0f1116", "#f6be45", "#ff6b3d"),
        "lines": [
            {"id": "l1", "text": "Torque wrenches click at limit!"},
            {"id": "l2", "text": "You would think sharp gear teeth slip inside the wrench head."},
            {"id": "l3", "text": "Look inside that chrome handle. One coiled spring presses a pivot."},
            {"id": "l4", "text": "When hand force beats spring tension, that tilted metal cube flips."},
            {"id": "l5", "text": "Steel hits steel tube loud so you stop turning fast."},
        ],
        "meta": {
            "c1": ("01", "GO", "", "PRESET SPRING · LOUD SNAP"),
            "c2": ("02", "NO SLIP", "MYTH", "HEAD NEVER STRIPS TEETH"),
            "c3": ("03", "PIVOT CUBE", "SPRING LOAD", "HANDLE TWIST SETS PRESSURE"),
            "c4": ("04", "TILT OVER", "TOGGLE SNAP", "TORQUE TIPS BLOCK SIDEWAYS"),
            "c5": ("05", "WALL CLICK", "STOP PULL", "INSTANT FEEL & SOUND CUE"),
            "d1": "COIL SPRING & PIVOT BLOCK",
            "d2": "BLOCK SNAPS AGAINST WALL",
            "stat": ("SPRING HOLDING INLINE", "TORQUE REACHED · TIPPING", "CUBE CLICKED WALL"),
        },
    },
    {
        "slug": "toilet-float-ballcock-valve",
        "title": "How Floating Plastic Balls Shut Off Water With Zero Sensors! 🚽💧",
        "core_principle": "buoyant_float_arm_leverage_seat_seal",
        "domain": "home_plumbing_mechanics",
        "narrative_archetype": "everyday_engineering",
        "complexity": "low",
        "hook_angle": "Rising tank water lifts a hollow air-filled float ball on a long lever arm multiplying tiny buoyancy into high-pressure valve seal",
        "description": "Inside your tank, a hollow plastic ball stops high-pressure city water without electricity! As water rises, a long lever multiplies the ball's float force to press a rubber plug tight over the inlet pipe. #Engineering #Plumbing #Shorts",
        "tags": ["plumbing", "physics", "engineering", "mechanics", "water", "home", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "siphon_float",
        "palette": ("#273c46", "#15232b", "#0b1318", "#38bdf8", "#f6be45"),
        "lines": [
            {"id": "l1", "text": "Plastic balls stop water!"},
            {"id": "l2", "text": "You would think heavy springs hold household water back tight."},
            {"id": "l3", "text": "Look inside the tank lid. Air fills that hollow ball."},
            {"id": "l4", "text": "Rising water lifts one long rod multiplying upward push force."},
            {"id": "l5", "text": "That rubber cap seals the inlet pipe until water drops."},
        ],
        "meta": {
            "c1": ("01", "GO", "", "AIR FLOAT · FULL SHUTOFF"),
            "c2": ("02", "NO SENSOR", "MYTH", "ZERO VALVES WITH CHIPS"),
            "c3": ("03", "LONG LEVER", "BUOYANT UP", "AIR BALL RIDES WATER TOP"),
            "c4": ("04", "LEVER GAIN", "FORCE PUSH", "MULTIPLIES FLOAT LIFT 6X"),
            "c5": ("05", "SEAL PLUG", "FLOW ZERO", "RUBBER CAP LOCKS PIPE"),
            "d1": "FLOAT LEVER ARM RATIO",
            "d2": "WATER LIFTS INLET PLUG",
            "stat": ("WATER RISING FAST", "LEVER PRESSING SEAL", "INLET VALVE PLUGGED"),
        },
    },
    {
        "slug": "scissor-car-jack-lead-screw",
        "title": "How One Thin Screw Lifts a 4,000-Pound Car With One Hand! 🚗🔩",
        "core_principle": "self_locking_acme_lead_screw_diamond_lift",
        "domain": "consumer_automotive_tools",
        "narrative_archetype": "impossible_mechanism",
        "complexity": "high",
        "hook_angle": "Pulling two corners of a hinged diamond frame inward via fine screw threads converts tiny hand turns into massive upward lift",
        "description": "A trunk scissor jack weighs just a few pounds yet lifts an entire car safely! Fine screw threads pull the diamond side joints together, multiplying hand torque so friction locks the threads solid at any height. #Engineering #Cars #Shorts",
        "tags": ["cars", "jack", "engineering", "physics", "mechanics", "tools", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "lead_screw_jack",
        "palette": ("#3a3230", "#211c1b", "#120e0e", "#ff6b3d", "#cbd5e1"),
        "lines": [
            {"id": "l1", "text": "One screw lifts heavy cars!"},
            {"id": "l2", "text": "You would think locking pins keep metal jacks raised high."},
            {"id": "l3", "text": "Look through that frame center. A threaded bar joins sides."},
            {"id": "l4", "text": "Spinning fine screw threads pulls both side hinges tight inward."},
            {"id": "l5", "text": "Shallow thread friction locks heavy weight dead without slipping down."},
        ],
        "meta": {
            "c1": ("01", "GO", "", "THIN SCREW · TON LIFT"),
            "c2": ("02", "NO PINS", "MYTH", "NOTHING NEEDS SIDE LOCKS"),
            "c3": ("03", "ACME THREAD", "SIDE PULL", "SCREW DRAWS HINGES INWARD"),
            "c4": ("04", "DIAMOND UP", "20X GAIN", "SMALL TURNS LIFT CAR HIGH"),
            "c5": ("05", "SELF LOCK", "NO DROP", "THREAD FRICTION HOLDS LOAD"),
            "d1": "DIAMOND SCREW PULL WIDTH",
            "d2": "SHALLOW PITCH LOCKS LOAD",
            "stat": ("TURNING LEAD SCREW", "HINGES PULLING INWARD", "LOCKED AT HEIGHT"),
        },
    },
    {
        "slug": "automatic-watch-winding-rotor",
        "title": "How Wristwatches Stay Running Forever Without Any Battery! ⌚⚙️",
        "core_principle": "eccentric_gravity_oscillating_rotor_mainspring_winder",
        "domain": "precision_consumer_mechanics",
        "narrative_archetype": "historical_micro_teardown",
        "complexity": "high",
        "hook_angle": "An off-center half-disc weight swings down under gravity as your wrist moves, winding the coil mainspring steadily",
        "description": "Mechanical watches never need batteries or daily hand winding—a heavy half-circle rotor inside swings with every flick of your arm to coil the center spring tight! #Engineering #Watches #Shorts",
        "tags": ["watch", "watches", "engineering", "mechanics", "physics", "design", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "winding_rotor",
        "palette": ("#2f3340", "#191c25", "#0d0f15", "#f6be45", "#ff6b3d"),
        "lines": [
            {"id": "l1", "text": "Motion runs steel watches!"},
            {"id": "l2", "text": "You would think tiny solar cells charge small watch wires."},
            {"id": "l3", "text": "Look behind that clear case. A half circle weight swings."},
            {"id": "l4", "text": "Each arm tilt pulls heavy brass down around center gears."},
            {"id": "l5", "text": "That spin coils a steel spring tight for steady power."},
        ],
        "meta": {
            "c1": ("01", "GO", "", "NO BATTERY · GRAVITY WIND"),
            "c2": ("02", "NO SOLAR", "MYTH", "ZERO CELLS OR WIRES INSIDE"),
            "c3": ("03", "HALF WEIGHT", "OFFSET ROTOR", "HEAVY BRASS SWINGS DOWN"),
            "c4": ("04", "GEAR TRAIN", "COIL WIND", "REDUCES SPIN TO STRONG TORQUE"),
            "c5": ("05", "SPRING FULL", "RUNS ON", "STORED TENSION TICKS HANDS"),
            "d1": "OFFSET GRAVITY WEIGHT",
            "d2": "COIL MAINSPRING BARREL",
            "stat": ("WRIST TILTING ROTOR", "WINDING CENTER COIL", "SPRING FULLY CHARGED"),
        },
    },
    {
        "slug": "oven-thermostat-capillary-bellows",
        "title": "How Ovens Hold 400°F Without Any Digital Thermometer! 🔥⚙️",
        "core_principle": "fluid_filled_capillary_tube_accordion_bellows",
        "domain": "kitchen_appliances_physics",
        "narrative_archetype": "everyday_engineering",
        "complexity": "high",
        "hook_angle": "Oil expanding inside an oven sensing bulb travels down a thin copper pipe to inflate accordion bellows that snap power off",
        "description": "Inside gas and electric ovens sits a thin copper tube ending in a metal bulb—heating the fluid pushes liquid down to expand ribbed bellows behind the knob, keeping temperature steady! #Engineering #Kitchen #Shorts",
        "tags": ["oven", "kitchen", "engineering", "physics", "appliances", "heat", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "bellows_capillary",
        "palette": ("#402e28", "#221815", "#120c0a", "#ff6b3d", "#f6be45"),
        "lines": [
            {"id": "l1", "text": "Trapped oil runs ovens!", "speed": 1.04},
            {"id": "l2", "text": "You would think electric wires measure heat inside kitchen ovens."},
            {"id": "l3", "text": "Look behind that dial plate. One long thin copper tube runs."},
            {"id": "l4", "text": "Burner heat swells liquid inside that copper bulb pushing metal bellows."},
            {"id": "l5", "text": "Swollen ribs press levers that shut heat off clean explaining why"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "NO WIRES · FLUID PUSH"),
            "c2": ("02", "NO SENSOR", "MYTH", "COPPER BULB CONTAINS NO WIRE"),
            "c3": ("03", "COPPER PIPE", "BULB FLUID", "LIQUID FILLS THIN TUBE"),
            "c4": ("04", "RIB EXPAND", "BELLOWS UP", "HEAT PRESSES ACCORDION OUT"),
            "c5": ("05", "HEAT CUT", "400°F HOLD", "LEVER TRIPS BURNER STEADY"),
            "d1": "FLUID BULB TO BELLOWS",
            "d2": "ACCORDION RIB STROKE",
            "stat": ("OVEN HEATING FLUID", "BELLOWS EXPANDING OUT", "BURNER CUT · 400°F"),
        },
    },
    {
        "slug": "washer-liquid-balance-ring",
        "title": "How Trapped Saltwater Stops Heavy Washing Machines Shaking! 🧺🌀",
        "core_principle": "hollow_toroid_brine_centrifugal_phase_lag",
        "domain": "home_appliances_physics",
        "narrative_archetype": "impossible_mechanism",
        "complexity": "medium",
        "hook_angle": "Dense saltwater inside a hollow drum rim flows opposite uneven wet clothes above resonance to cancel vibration",
        "description": "How does a spinning washer drum stay steady when wet jeans bunch up on one side? A hollow sealed ring inside the rim holds saltwater that shifts directly opposite the heavy clothes! #Engineering #Physics #Shorts",
        "tags": ["washer", "appliances", "engineering", "physics", "mechanics", "resonance", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "winding_rotor",
        "palette": ("#242e3b", "#131922", "#090d12", "#38bdf8", "#ff6b3d"),
        "lines": [
            {"id": "l1", "text": "Moving liquid stops shake!", "speed": 0.96},
            {"id": "l2", "text": "You would think thick rubber blocks absorb violent spin shakes."},
            {"id": "l3", "text": "Look inside the tub rim. Heavy brine fills one hollow ring."},
            {"id": "l4", "text": "Heavy wet laundry throws spin centers off, lagging liquid behind."},
            {"id": "l5", "text": "Fluid settles straight across from heavy wet cloth loads showing how"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "LIQUID RIM · ZERO WOBBLE"),
            "c2": ("02", "NO BLOCK", "MYTH", "RUBBER ALONE CAN NOT BALANCE"),
            "c3": ("03", "BRINE RING", "SEALED TUB", "FLUID FILLS HOLLOW TRACK"),
            "c4": ("04", "PHASE LAG", "OPPOSITE PULL", "LIQUID SLIDES OPPOSITE LOAD"),
            "c5": ("05", "BALANCED", "SMOOTH SPIN", "SELF-CENTERS AT FULL RPM"),
            "d1": "HOLLOW SALTWATER BALANCER",
            "d2": "OPPOSITE MASS COUNTERBALANCE",
            "stat": ("HEAVY LOAD WOBBLING", "BRINE SHIFTING OPPOSITE", "DRUM SPIN BALANCED"),
        },
    },
    {
        "slug": "oven-door-counterbalance-hinge",
        "title": "Why 20-Pound Oven Doors Hover Half-Open Effortlessly! 🔥⚙️",
        "core_principle": "compound_cam_link_tension_spring_door_hover",
        "domain": "kitchen_mechanics",
        "narrative_archetype": "everyday_engineering",
        "complexity": "low",
        "hook_angle": "Curved pivot cams stretch hidden frame springs with rising leverage so door torque balances gravity at every angle",
        "description": "Why can you leave a heavy glass oven door cracked halfway open without it slamming down or snapping shut? Curved hinge cams vary spring leverage continuously to match gravity! #Engineering #Kitchen #Shorts",
        "tags": ["oven", "kitchen", "hinge", "engineering", "physics", "mechanics", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "toggle_click",
        "palette": ("#241f1c", "#14110f", "#070605", "#f6be45", "#fb923c"),
        "lines": [
            {"id": "l1", "text": "Hidden springs balance doors!", "speed": 1.10},
            {"id": "l2", "text": "You would think tight door hinges pinch metal frames shut."},
            {"id": "l3", "text": "Look inside the lower frame. Curved steel arms pull down."},
            {"id": "l4", "text": "Opening the glass door stretches coil springs across rolling cams."},
            {"id": "l5", "text": "Changing cam curves match heavy door drops every single inch showing how"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "ZERO FRICTION · HOVER CAM"),
            "c2": ("02", "NO CLAMP", "MYTH", "FRICTION ALONE WEARS FAST"),
            "c3": ("03", "CURVED CAM", "PIVOT LINK", "HIDES UNDER FRAME RAILS"),
            "c4": ("04", "SPRING PULL", "VARIABLE ARM", "LEVERAGE MATCHES DOOR DROP"),
            "c5": ("05", "SOFT HOVER", "ANY ANGLE", "BALANCES 20 LB DOOR CLEAN"),
            "d1": "CAM LEVER ARM CURVE",
            "d2": "VARIABLE SPRING TORQUE",
            "stat": ("DOOR CLOSED SEALED", "CAM STRETCHING SPRING", "HOVERING MID-OPEN"),
        },
    },
    {
        "slug": "retractable-tape-measure-spiral-spring",
        "title": "How Coiled Clock Springs Rewind Steel Tape Measures Fast! 📏⚙️",
        "core_principle": "coiled_constant_torque_clockwork_ribbon_retractor",
        "domain": "everyday_desk_mechanics",
        "narrative_archetype": "historical_micro_teardown",
        "complexity": "high",
        "hook_angle": "Pulling a graduated steel blade winds an inner flat clockwork coil tighter until thumb release snaps it home",
        "description": "What pulls 25 feet of metal tape back inside a tiny plastic case? A curled clockwork steel spring winds tighter around the center arbor with every foot you pull! #Engineering #Tools #Shorts",
        "tags": ["tools", "tape", "engineering", "physics", "mechanics", "diy", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "winding_rotor",
        "palette": ("#163340", "#0c1e27", "#050d12", "#22d3ee", "#34d399"),
        "lines": [
            {"id": "l1", "text": "Clock springs rewind tape!", "speed": 1.07},
            {"id": "l2", "text": "You would think tight rubber cords drag heavy rulers back."},
            {"id": "l3", "text": "Look inside that plastic shell. Rolled steel coils fill center."},
            {"id": "l4", "text": "Pulling marked metal blades tightens flat coils around brass."},
            {"id": "l5", "text": "Pressing side release tabs makes that coiled ribbon whip straight home showing how"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "CLOCK SPRING · 25 FT PULL"),
            "c2": ("02", "NO RUBBER", "MYTH", "ELASTIC STRETCHES OUT FAST"),
            "c3": ("03", "FLAT COIL", "STEEL SPIRAL", "WOUND INSIDE CENTER DRUM"),
            "c4": ("04", "TORQUE WIND", "TIGHT ARBOR", "EXTENDING BLADE WINDS CORE"),
            "c5": ("05", "SNAP BACK", "EVEN PULL", "STORED TENSION WINDS TAPE"),
            "d1": "CENTER ARBOR RIBBON COIL",
            "d2": "CONSTANT TORQUE RETURN",
            "stat": ("BLADE LOCKED OUT", "SPIRAL COIL WOUND TIGHT", "REWINDING SMOOTHLY"),
        },
    },
    {
        "slug": "smoke-detector-photoelectric-maze",
        "title": "How Dark Plastic Mazes Catch Invisible Smoke Beams Instantly! 🚨🔬",
        "core_principle": "optical_labyrinth_scattered_infrared_beam_trigger",
        "domain": "fire_protection_physics",
        "narrative_archetype": "failure_stress_test",
        "complexity": "medium",
        "hook_angle": "An angled infrared emitter fires past a baffled black trap until floating smoke particles scatter light into a photodiode",
        "description": "Inside photoelectric smoke alarms sits a pitch-black plastic maze! Invisible infrared light misses the light sensor completely in clean air—until microscopic smoke reflects beams straight in! #Engineering #Safety #Shorts",
        "tags": ["safety", "smoke", "optics", "engineering", "physics", "sensors", "howitworks", "3D", "shorts", "#Shorts"],
        "archetype": "iris_blades",
        "palette": ("#0f2744", "#08172b", "#030a14", "#e0f2fe", "#38bdf8"),
        "lines": [
            {"id": "l1", "text": "Dark mazes catch smoke!", "speed": 0.96},
            {"id": "l2", "text": "You would think home smoke alarms sniff gas with chemical pads."},
            {"id": "l3", "text": "Look under that vented cap. Angled dark walls form light traps."},
            {"id": "l4", "text": "Clean air lets infrared light shoot right past blind sensors."},
            {"id": "l5", "text": "Drifting smoke ash throws stray beams across dark black diodes showing how"},
        ],
        "meta": {
            "c1": ("01", "GO", "", "ZERO SMELL · LIGHT SCATTER"),
            "c2": ("02", "NO SNIFFER", "MYTH", "OPTICAL MAZE SEES PARTICLES"),
            "c3": ("03", "LIGHT TRAP", "BAFFLE MAZE", "BLOCKS STRAIGHT WALL BOUNCE"),
            "c4": ("04", "SCATTER IN", "MIE REFLECT", "SMOKE BENDS INFRARED BEAM"),
            "c5": ("05", "SIREN TRIP", "FAST ALARM", "PHOTODIODE TRIGGERS INSTANTLY"),
            "d1": "ANGLED LIGHT TRAP BAFFLES",
            "d2": "SMOKE SCATTER PATH TO DIODE",
            "stat": ("BEAM MISSING SENSOR", "SMOKE SCATTERING LIGHT", "ALARM TRIGGERED LIVE"),
        },
    },
]


def _select_variety_profile(spec):
    """Rotate TTS voice, visual aesthetic palette, narrative archetype, and dynamic pacing avoiding consecutive repeats."""
    vault = load_vault()
    topics = vault.get("topics", [])
    idx = len(topics)
    last = topics[-1] if topics else {}

    last_voice = last.get("tts_voice", "")
    if spec.get("voice"):
        voice = spec["voice"]
    elif last_voice in VOICE_POOL:
        voice = VOICE_POOL[(VOICE_POOL.index(last_voice) + 1) % len(VOICE_POOL)]
    else:
        voice = VOICE_POOL[idx % len(VOICE_POOL)]

    last_aesthetic = last.get("visual_aesthetic", "")
    palette_names = [p["name"] for p in AESTHETIC_PALETTES]
    if last_aesthetic in palette_names:
        aesthetic = AESTHETIC_PALETTES[(palette_names.index(last_aesthetic) + 1) % len(AESTHETIC_PALETTES)]
    else:
        aesthetic = AESTHETIC_PALETTES[idx % len(AESTHETIC_PALETTES)]

    archetype_key = spec.get("narrative_archetype")
    if archetype_key not in SCRIPT_ARCHETYPES:
        keys = list(SCRIPT_ARCHETYPES.keys())
        archetype_key = keys[idx % len(keys)]

    complexity = spec.get("complexity", "medium")
    pacing = PACING_PROFILES.get(complexity, PACING_PROFILES["medium"])
    return voice, aesthetic, archetype_key, pacing


def _pick_next_topics(count):
    return prioritize_topic_candidates(TOPIC_BLUEPRINTS)[:count]


def _write_project_files(spec):
    slug = spec["slug"]
    proj_dir = os.path.join(PROJECTS_DIR, slug)
    src_dir = os.path.join(proj_dir, "src")
    assets_dir = os.path.join(proj_dir, "assets")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(assets_dir, exist_ok=True)

    voice, aesthetic, narrative_key, pacing = _select_variety_profile(spec)
    archetype_info = SCRIPT_ARCHETYPES[narrative_key]
    c0, c1, c2 = aesthetic["bg"]
    acc1 = aesthetic["acc1"]
    acc2 = aesthetic["acc2"]
    acc_hud = aesthetic["hud"]
    badge_col = aesthetic["badge"]
    frame_col = aesthetic["frame"]
    glass_col = aesthetic["glass"]
    key_col = aesthetic["key_color"]
    rim_col = aesthetic["rim_color"]

    write_studio_hdr(os.path.join(assets_dir, "studio.hdr"), preset_name=aesthetic["name"])

    with open(os.path.join(proj_dir, "FACTS.md"), "w", encoding="utf-8") as f:
        f.write(f"# {slug} — Engineering Facts\n\n- **Principle:** `{spec['core_principle']}`\n- **How it works:** {spec['hook_angle']}.\n")
    with open(os.path.join(proj_dir, "TREATMENT.md"), "w", encoding="utf-8") as f:
        f.write(
            f"# Treatment: {slug}\n\n"
            f"- 5-beat 3D cutaway teardown ({spec['archetype']}) | Narrative: **{archetype_info['label']}** (`{narrative_key}`)\n"
            f"- Aesthetic: **{aesthetic['name']}** | Pacing: `{pacing['name']}` ({pacing['speed']}x, {pacing['bpm']} BPM)\n"
        )
    with open(os.path.join(proj_dir, "CREDITS"), "w", encoding="utf-8") as f:
        f.write(
            f"Project: {slug}\nStyle: Exploded Teardown ({aesthetic['name']})\n"
            f"Framework: Lemo-Opuscar\nVoice: Kokoro ONNX {voice}\n"
        )

    meta_doc = {
        "slug": slug,
        "title": spec["title"],
        "description": spec["description"],
        "tags": spec["tags"],
        "category_id": "28",
        "privacy_status": "unlisted",
        "core_principle": spec["core_principle"],
        "domain": spec["domain"],
        "hook_angle": spec["hook_angle"],
        "tts_voice": voice,
        "visual_aesthetic": aesthetic["name"],
        "narrative_archetype": narrative_key,
        "pacing_profile": pacing["name"],
        "circular_loop": True,
        "hdr_environment": aesthetic["name"],
        "poster_time": 12.2,
        "video_file": f"{slug}.mp4",
        "poster_file": "poster.jpg",
        "subtitles_file": "subtitles_en.srt",
    }
    with open(os.path.join(proj_dir, "METADATA.json"), "w", encoding="utf-8") as f:
        json.dump(meta_doc, f, indent=2)

    lines_doc = [
        {
            "id": ln["id"],
            "text": ln["text"],
            "voice": voice,
            "speed": float(ln.get("speed", max(1.04, min(1.08, pacing["speed"])) if ln["id"] == "l1" else pacing["speed"])),
            "lang": "en-us",
        }
        for ln in spec["lines"]
    ]
    with open(os.path.join(proj_dir, "lines.json"), "w", encoding="utf-8") as f:
        json.dump(lines_doc, f, indent=2)

    with open(os.path.join(proj_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{slug} — Cutaway</title>
<style>
  html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #0d0e10; }}
  canvas {{ position: fixed; left: 0; top: 0; width: 100vw; height: 100vh; display: block; }}
</style>
<script type="importmap">
{{
  "imports": {{
    "three": "/node_modules/three/build/three.module.js",
    "three/addons/": "/node_modules/three/examples/jsm/"
  }}
}}
</script>
</head>
<body>
<canvas id="gl"></canvas>
<canvas id="hud"></canvas>
<script type="module" src="./src/main.js"></script>
</body>
</html>
""")

    with open(os.path.join(proj_dir, "gen_voice_kokoro.py"), "w", encoding="utf-8") as f:
        f.write('''"""Offline lightweight int8 Kokoro ONNX voice synthesis -> voices/<id>.wav + voices/dur.json."""
import json, os, shutil, sys
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get("LIB", r"C:\\Users\\dhina\\lemo-opuscar")
MODEL = os.path.join(LIB, "models", "kokoro", "kokoro-v1.0.int8.onnx")
VOICES = os.path.join(LIB, "models", "kokoro", "voices-v1.0.bin")

try:
    import espeakng_loader
    espeak_dir = os.path.realpath(espeakng_loader.get_data_path())
    if len(espeak_dir.encode("utf-8")) >= 160:
        short = os.path.realpath(os.path.join(os.path.expanduser("~"), ".cache", "lemo-opuscar", "espeak-ng-data"))
        stamp = os.path.join(short, ".source")
        if not (os.path.isdir(short) and os.path.exists(stamp) and open(stamp).read() == espeak_dir):
            shutil.rmtree(short, ignore_errors=True)
            shutil.copytree(espeak_dir, short)
            open(stamp, "w").write(espeak_dir)
        espeakng_loader.get_data_path = lambda: short
except Exception:
    pass

from kokoro_onnx import Kokoro
lines_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "lines.json")
out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "voices")
lines = json.load(open(lines_path, encoding="utf-8"))
kokoro = Kokoro(MODEL, VOICES)
os.makedirs(out_dir, exist_ok=True)
dur = {}
def _synth(ln_obj, spd):
    a, srate = kokoro.create(ln_obj["text"], voice=ln_obj.get("voice", "am_michael"), speed=spd, lang=ln_obj.get("lang", "en-us"))
    pk = float(np.abs(a).max()) if len(a) else 0.0
    hits = np.where(np.abs(a) > pk * 0.02)[0]
    if len(hits):
        a = a[max(0, int(hits[0]) - int(0.03 * srate)) : min(len(a), int(hits[-1]) + int(0.08 * srate))]
    return a, srate

for ln in lines:
    spd = float(ln.get("speed", 1.09))
    audio, sr = _synth(ln, spd)
    cur_dur = len(audio) / sr if sr else 0.0
    if ln["id"] == "l1" and (cur_dur < 1.53 or cur_dur > 1.67) and cur_dur > 0.2:
        for _ in range(2):
            adj = min(1.38, max(0.85, spd * (cur_dur / 1.60)))
            if abs(adj - spd) < 0.01:
                break
            spd = adj
            audio, sr = _synth(ln, spd)
            cur_dur = len(audio) / sr
            if 1.53 <= cur_dur <= 1.67:
                break
    sf.write(os.path.join(out_dir, f"{ln['id']}.wav"), audio, sr)
    dur[ln['id']] = round(len(audio) / sr, 3)
    print(f"{ln['id']} {dur[ln['id']]}s (spd={spd:.2f}) | {ln['text']}")
with open(os.path.join(out_dir, "dur.json"), "w", encoding="utf-8") as f:
    json.dump(dur, f, indent=2)
print("wrote", os.path.join(out_dir, "dur.json"))
''')

    m = spec["meta"]
    beat_meta_dict = {
        "l1": {"role": "hook", "index": m["c1"][0], "metric": m["c1"][1], "title": m["c1"][2], "spec": m["c1"][3], "anchor": "partA"},
        "l2": {"role": "assumption", "index": m["c2"][0], "metric": m["c2"][1], "title": m["c2"][2], "spec": m["c2"][3], "anchor": "housing"},
        "l3": {"role": "cutaway", "index": m["c3"][0], "metric": m["c3"][1], "title": m["c3"][2], "spec": m["c3"][3], "anchor": "partB"},
        "l4": {"role": "inversion", "index": m["c4"][0], "metric": m["c4"][1], "title": m["c4"][2], "spec": m["c4"][3], "anchor": "partC"},
        "l5": {"role": "loop", "index": m["c5"][0], "metric": m["c5"][1], "title": m["c5"][2], "spec": m["c5"][3], "anchor": "partD"},
    }
    with open(os.path.join(proj_dir, "gen_karaoke.py"), "w", encoding="utf-8") as f:
        f.write(f'''"""Derive timeline.json, src/timeline.js, src/karaoke.js, and out/cues.json strictly from voices/dur.json."""
import difflib, json, os, re
from faster_whisper import WhisperModel

HERE = os.path.dirname(os.path.abspath(__file__))
lines_data = json.load(open(os.path.join(HERE, "lines.json"), encoding="utf-8"))
dur_map = json.load(open(os.path.join(HERE, "voices", "dur.json"), encoding="utf-8"))
LEAD_IN, GAP_HOOK, GAP, TAIL = 0.06, {pacing['gap_hook']}, {pacing['gap']}, {pacing['tail']}
beat_meta = {json.dumps(beat_meta_dict, indent=4)}

cursor, voice_lines, secs = LEAD_IN, [], []
for i, ln in enumerate(lines_data):
    lid, wdur = ln["id"], float(dur_map[ln["id"]])
    t0, t1 = round(cursor, 3), round(cursor + wdur, 3)
    gap_use = GAP_HOOK if i == 1 else GAP
    sec_start = 0.0 if i == 0 else round(cursor - gap_use * 0.5, 3)
    voice_lines.append({{"id": lid, "t0": t0, "t1": t1, "dur": wdur, "text": ln.get("asr", ln["text"])}})
    secs.append({{"id": beat_meta[lid]["role"], "t": sec_start, "beat": lid}})
    cursor = t1 + (GAP_HOOK if i == 0 else GAP)

DUR = round(voice_lines[-1]["t1"] + TAIL, 2)
for i in range(len(secs)):
    nxt = secs[i + 1]["t"] if i + 1 < len(secs) else DUR
    secs[i]["dur"] = round(nxt - secs[i]["t"], 3)

model = WhisperModel("base.en", device="cpu", compute_type="int8")

def align_words(display_words, whisper_words):
    w_flat, w_map = [], []
    for wi, w in enumerate(whisper_words):
        for tok in (re.findall(r"[a-z0-9]+", w["word"].lower()) or [w["word"].lower().strip()]):
            w_flat.append(tok); w_map.append(wi)
    d_flat, d_map = [], []
    for idx, dw in enumerate(display_words):
        for s in re.findall(r"[a-z0-9]+", dw.lower().replace("'", "")):
            d_flat.append(s); d_map.append(idx)
    sm = difflib.SequenceMatcher(None, d_flat, w_flat, autojunk=False)
    disp_spans = [[] for _ in display_words]
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("equal", "replace"):
            cd, cw = i2 - i1, j2 - j1
            for k in range(cd):
                dk = d_map[i1 + k]
                if cw > 0:
                    ws = w_map[j1 + min(cw - 1, (k * cw) // cd)]
                    we = w_map[j1 + min(cw - 1, ((k + 1) * cw - 1) // cd)]
                    disp_spans[dk].append((whisper_words[ws]["start"], whisper_words[we]["end"]))
    out, last_t = [], (whisper_words[0]["start"] if whisper_words else 0.0)
    total_end = whisper_words[-1]["end"] if whisper_words else 1.0
    for idx, dw in enumerate(display_words):
        spans = disp_spans[idx]
        t0 = max(last_t, min(s[0] for s in spans) if spans else last_t)
        t1 = max(t0 + 0.06, max(s[1] for s in spans) if spans else min(total_end, t0 + 0.16))
        last_t = t1
        out.append({{"text": dw, "t0": round(t0, 3), "t1": round(t1, 3)}})
    return out

def chunk_words(aligned):
    chunks, i, n = [], 0, len(aligned)
    while i < n:
        rem = n - i
        take = rem if rem <= 4 else (3 if rem == 5 else 3)
        if rem > 5:
            for k in (3, 2, 4):
                if i + k <= n and re.search(r"[,.:;?!]$", aligned[i + k - 1]["text"]) and (n - (i + k) != 1):
                    take = k; break
            if n - (i + take) == 1: take = 2
        grp = aligned[i : i + take]
        chunks.append({{"t0": grp[0]["t0"], "t1": grp[-1]["t1"], "words": grp}})
        i += take
    return chunks

all_chunks, cues_out = [], []
for vl in voice_lines:
    segs, _ = model.transcribe(os.path.join(HERE, "voices", f"{{vl['id']}}.wav"), language="en", word_timestamps=True, beam_size=5)
    w_words = [{{"word": w.word.strip(), "start": float(w.start) + vl["t0"], "end": float(w.end) + vl["t0"]}} for s in segs for w in (s.words or [])]
    line_chunks = chunk_words(align_words(vl["text"].split(), w_words))
    for idx, ch in enumerate(line_chunks):
        ch["t1"] = round(min(line_chunks[idx + 1]["t0"] - 0.01, ch["t1"] + 0.12) if idx + 1 < len(line_chunks) else min(vl["t1"], ch["t1"] + 0.08), 3)
        ws = ch["words"]
        for wi in range(len(ws) - 1):
            if ws[wi]["t1"] < ws[wi + 1]["t0"]: ws[wi]["t1"] = ws[wi + 1]["t0"]
        all_chunks.append(ch); cues_out.append({{"t0": ch["t0"], "t1": ch["t1"], "text": " ".join(w["text"] for w in ws)}})

callouts = []
for i, vl in enumerate(voice_lines):
    mt = beat_meta[vl["id"]]
    t_s = secs[i]["t"] if i > 0 else 0.04
    t_e = round((secs[i + 1]["t"] - 0.03) if i + 1 < len(secs) else (DUR - 0.06), 3)
    callouts.append({{"id": f"c{{i+1}}", "index": mt["index"], "metric": mt["metric"], "title": mt["title"], "spec": mt["spec"], "t0": round(max(0.04, t_s), 3), "t1": t_e, "anchor": mt["anchor"], "colX": 72, "colY": 200}})

dim_cues = [
    {{"id": "d1", "label": {json.dumps(m["d1"])}, "t0": round(secs[2]["t"] + 0.20, 3), "t1": round(secs[3]["t"] - 0.10, 3)}},
    {{"id": "d2", "label": {json.dumps(m["d2"])}, "t0": round(secs[3]["t"] + 0.20, 3), "t1": round(secs[4]["t"] - 0.10, 3)}},
]

json.dump({{"dur": DUR, "fps": 24, "bpm": {pacing['bpm']}, "secs": secs, "voice_lines": voice_lines, "callouts": callouts, "dimension_cues": dim_cues}}, open(os.path.join(HERE, "timeline.json"), "w", encoding="utf-8"), indent=2)
os.makedirs(os.path.join(HERE, "src"), exist_ok=True)
with open(os.path.join(HERE, "src", "timeline.js"), "w", encoding="utf-8") as f:
    f.write(f"export const DUR = {{DUR}};\\nexport const FPS = 24;\\nexport const BPM = {pacing['bpm']};\\n\\nexport const SECS = {{json.dumps(secs, indent=2)}};\\n\\nexport const VOICE_LINES = {{json.dumps(voice_lines, indent=2)}};\\n\\nexport const CALLOUTS = {{json.dumps(callouts, indent=2)}};\\n\\nexport const DIMENSION_CUES = {{json.dumps(dim_cues, indent=2)}};\\n")
with open(os.path.join(HERE, "src", "karaoke.js"), "w", encoding="utf-8") as f:
    f.write(f"export const KARAOKE_CHUNKS = {{json.dumps(all_chunks, indent=2)}};\\n")
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
json.dump(cues_out, open(os.path.join(HERE, "out", "cues.json"), "w", encoding="utf-8"), indent=2)
print(f"DUR={{DUR:.2f}}s | {{len(all_chunks)}} karaoke chunks")
''')

    with open(os.path.join(proj_dir, "mix.py"), "w", encoding="utf-8") as f:
        f.write(f'''"""Delegate project audio mix to core/mix.py procedural mechanical foley + -14 LUFS builder."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(WORKSPACE, "core"))
from mix import build_short_mix
if __name__ == "__main__":
    build_short_mix(HERE, bpm={pacing['bpm']})
''')

    with open(os.path.join(proj_dir, "build.sh"), "w", encoding="utf-8") as f:
        f.write(f"""#!/bin/sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${{LIB:-/c/Users/dhina/lemo-opuscar}}
cd "$LIB"
"$LIB/.venv/bin/python" "$HERE/gen_voice_kokoro.py" "$HERE/lines.json" "$HERE/voices"
"$LIB/.venv/bin/python" core/tts/asr_check.py "$HERE/lines.json" "$HERE/voices" --lang en
"$LIB/.venv/bin/python" "$HERE/gen_karaoke.py"
node core/render/events.mjs "$HERE" --size 1080x1920
node core/render/readcheck.mjs "$HERE" --size 1080x1920
"$LIB/.venv/bin/python" core/render/srt.py "$HERE/out/cues.json" "$HERE/subtitles_en.srt"
node core/render/video.mjs "$HERE" --size 1080x1920 --fps 24 --workers 2 --out "$HERE/out/video.mp4"
"$LIB/.venv/bin/python" "$HERE/mix.py"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/{slug}.mp4" 24 1
""")

    with open(os.path.join(src_dir, "scene.js"), "w", encoding="utf-8") as f:
        f.write(f"""import * as THREE from 'three';
import {{ RGBELoader }} from 'three/addons/loaders/RGBELoader.js';
import {{ EffectComposer }} from 'three/addons/postprocessing/EffectComposer.js';
import {{ RenderPass }} from 'three/addons/postprocessing/RenderPass.js';
import {{ SSAOPass }} from 'three/addons/postprocessing/SSAOPass.js';
import {{ UnrealBloomPass }} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {{ OutputPass }} from 'three/addons/postprocessing/OutputPass.js';
import {{ ShaderPass }} from 'three/addons/postprocessing/ShaderPass.js';
import {{ FXAAShader }} from 'three/addons/shaders/FXAAShader.js';

export function createMachinedNormalMaps() {{
  const size = 128;
  const brushed = new Uint8Array(size * size * 4);
  const grain = new Uint8Array(size * size * 4);
  const rough = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {{
    const band = Math.sin(y * 1.73) * 14 + Math.cos(y * 3.91) * 9;
    for (let x = 0; x < size; x++) {{
      const i = (y * size + x) * 4;
      const hash = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453;
      const noise = (hash - Math.floor(hash)) - 0.5;
      const nx = Math.max(0, Math.min(255, Math.round(128 + noise * 18)));
      const ny = Math.max(0, Math.min(255, Math.round(128 + band + noise * 12)));
      brushed[i] = nx; brushed[i + 1] = ny; brushed[i + 2] = 250; brushed[i + 3] = 255;

      const gnx = Math.max(0, Math.min(255, Math.round(128 + noise * 30)));
      const gny = Math.max(0, Math.min(255, Math.round(128 + ((Math.sin((x + y) * 2.3)) * 10) + noise * 24)));
      grain[i] = gnx; grain[i + 1] = gny; grain[i + 2] = 248; grain[i + 3] = 255;

      const rv = Math.max(30, Math.min(235, Math.round(132 + band * 1.4 + noise * 36)));
      rough[i] = rv; rough[i + 1] = rv; rough[i + 2] = rv; rough[i + 3] = 255;
    }}
  }}
  const mk = (buf, srgb = false) => {{
    const t = new THREE.DataTexture(buf, size, size, THREE.RGBAFormat);
    t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(3, 3);
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    t.needsUpdate = true;
    return t;
  }};
  return {{ brushedNormal: mk(brushed), grainNormal: mk(grain), metalRoughness: mk(rough) }};
}}

export async function createStudioScene(canvas, W, H) {{
  const renderer = new THREE.WebGLRenderer({{ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' }});
  renderer.setSize(W, H, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(256, 200, 20, 256, 256, 360);
  g.addColorStop(0, '{c0}'); g.addColorStop(0.55, '{c1}'); g.addColorStop(1, '{c2}');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 512, 512);
  const bgTex = new THREE.CanvasTexture(c); bgTex.colorSpace = THREE.SRGBColorSpace; scene.background = bgTex;

  // Automated HDRI IBL via RGBELoader + PMREMGenerator (zero flat ambient/hemisphere fill)
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const hdrTex = await new RGBELoader().loadAsync('./assets/studio.hdr');
  const envRT = pmrem.fromEquirectangular(hdrTex);
  scene.environment = envRT.texture;
  scene.environmentIntensity = 1.35;
  hdrTex.dispose();
  pmrem.dispose();

  const camera = new THREE.PerspectiveCamera(36, W / H, 0.05, 40);
  const keyLight = new THREE.DirectionalLight({key_col}, 2.9);
  keyLight.position.set(2.4, 3.2, 3.4);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.camera.near = 0.5;
  keyLight.shadow.camera.far = 12;
  keyLight.shadow.camera.left = -1.8;
  keyLight.shadow.camera.right = 1.8;
  keyLight.shadow.camera.top = 1.8;
  keyLight.shadow.camera.bottom = -1.8;
  keyLight.shadow.bias = -0.0005;
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight({rim_col}, 2.1);
  rimLight.position.set(-2.2, 1.8, -2.4);
  scene.add(rimLight);

  const accentGlow = new THREE.PointLight('{acc2}', 0.55, 2.8, 1.6);
  accentGlow.position.set(0.0, 0.08, 0.48);
  scene.add(accentGlow);

  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, {{ type: THREE.HalfFloatType }}));
  const renderPass = new RenderPass(scene, camera);
  const ssaoPass = new SSAOPass(scene, camera, W, H);
  ssaoPass.kernelRadius = 0.28;
  ssaoPass.minDistance = 0.0012;
  ssaoPass.maxDistance = 0.14;
  ssaoPass.output = SSAOPass.OUTPUT.Default;
  const bloomPass = new UnrealBloomPass(new THREE.Vector2(W, H), 0.18, 0.36, 1.25);
  const outputPass = new OutputPass();
  const fxaaPass = new ShaderPass(FXAAShader);
  fxaaPass.material.uniforms['resolution'].value.set(1 / W, 1 / H);

  composer.addPass(renderPass);
  composer.addPass(ssaoPass);
  composer.addPass(bloomPass);
  composer.addPass(outputPass);
  composer.addPass(fxaaPass);

  const post = {{ composer, ssao: ssaoPass, bloom: bloomPass, fxaa: fxaaPass }};
  return {{ renderer, scene, camera, keyLight, rimLight, accentGlow, post, maps: createMachinedNormalMaps() }};
}}
""")

    s0, s1, s2 = m["stat"]
    with open(os.path.join(src_dir, "overlay.js"), "w", encoding="utf-8") as f:
        f.write(f"""import * as THREE from 'three';
import {{ clamp, seg, eo }} from '/core/lib.js';
import {{ CALLOUTS, DIMENSION_CUES }} from './timeline.js';
import {{ KARAOKE_CHUNKS }} from './karaoke.js';

const FONT_SANS = '"Inter", "Segoe UI", "DejaVu Sans", Arial, sans-serif';
const FONT_MONO = '"JetBrains Mono", "Consolas", "DejaVu Sans Mono", monospace';

export function projectToScreen(obj, camera, w, h) {{
  const v = new THREE.Vector3(); obj.getWorldPosition(v); v.project(camera);
  return {{ x: (v.x * 0.5 + 0.5) * w, y: (-v.y * 0.5 + 0.5) * h, visible: v.z < 1.0 }};
}}
function drawRoundedRect(ctx, x, y, w, h, r) {{
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r); ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h); ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r); ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
}}
export function drawOverlay(ctx, t, camera, anchors, w, h, midActive, finalActive) {{
  ctx.clearRect(0, 0, w, h);
  const texts = [];
  ctx.save();
  ctx.font = `600 18px ${{FONT_MONO}}`; ctx.fillStyle = 'rgba(241, 239, 233, 0.54)'; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
  ctx.fillText('EXPLODED TEARDOWN · {aesthetic["tag"]}', 64, 140);
  texts.push({{ id: 'hdr_model', text: 'EXPLODED TEARDOWN · {aesthetic["tag"]}', x0: 64, y0: 140, x1: 540, y1: 166, pass: true }});
  const statStr = finalActive ? '{s2}' : (midActive ? '{s1}' : '{s0}');
  ctx.font = `700 22px ${{FONT_MONO}}`; ctx.textAlign = 'right';
  ctx.fillStyle = finalActive ? '{badge_col}' : (midActive ? '{acc1}' : '{acc_hud}');
  ctx.fillText(statStr, w - 64, 138);
  texts.push({{ id: 'live_stat', text: statStr, x0: w - 380, y0: 138, x1: w - 64, y1: 168, pass: true }});
  ctx.restore();

  for (const c of CALLOUTS) {{
    if (t < c.t0 || t > c.t1) continue;
    const fadeIn = eo(seg(t, c.t0, c.t0 + 0.22)), fadeOut = 1 - seg(t, c.t1 - 0.16, c.t1);
    const alpha = clamp(Math.min(fadeIn, fadeOut), 0, 1);
    const pt = projectToScreen(anchors[c.anchor], camera, w, h);
    const cardW = 730, cardH = 148, cardX = c.colX, cardY = c.colY;
    ctx.save(); ctx.globalAlpha = alpha;
    if (pt.visible) {{
      const targetX = clamp(pt.x, 70, w - 70), targetY = clamp(pt.y, 380, 1110);
      ctx.strokeStyle = '{acc_hud}'; ctx.lineWidth = 2.8; ctx.beginPath();
      ctx.moveTo(cardX + 42, cardY + cardH); ctx.lineTo(cardX + cardW * 0.45, cardY + cardH + 20); ctx.lineTo(targetX, targetY); ctx.stroke();
      ctx.fillStyle = '{acc_hud}'; ctx.beginPath(); ctx.arc(targetX, targetY, 7, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#f1efe9'; ctx.lineWidth = 2; ctx.stroke();
    }}
    const slideOffset = (1 - fadeIn) * 14;
    ctx.fillStyle = 'rgba(13, 14, 16, 0.90)'; drawRoundedRect(ctx, cardX - slideOffset, cardY, cardW, cardH, 12); ctx.fill();
    ctx.strokeStyle = 'rgba(241, 239, 233, 0.20)'; ctx.lineWidth = 1.6; ctx.stroke();
    ctx.fillStyle = '{acc_hud}'; ctx.font = `700 22px ${{FONT_MONO}}`; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    ctx.fillText(c.index, cardX + 22 - slideOffset, cardY + 16);
    ctx.fillStyle = 'rgba(241, 239, 233, 0.88)'; ctx.font = `700 24px ${{FONT_SANS}}`;
    ctx.fillText(c.title, cardX + 68 - slideOffset, cardY + 14);
    ctx.fillStyle = c.id === 'c5' ? '{badge_col}' : '{acc_hud}'; ctx.font = `800 58px ${{FONT_SANS}}`;
    const mw = ctx.measureText(c.metric).width;
    if (mw > cardW - 44) ctx.font = `800 ${{Math.floor(58 * ((cardW - 44) / mw))}}px ${{FONT_SANS}}`;
    ctx.fillText(c.metric, cardX + 22 - slideOffset, cardY + 46);
    ctx.fillStyle = 'rgba(241, 239, 233, 0.72)'; ctx.font = `600 20px ${{FONT_MONO}}`;
    ctx.fillText(c.spec, cardX + 24 - slideOffset, cardY + 114);
    ctx.restore();
    texts.push({{ id: `callout_${{c.id}}`, text: `${{c.index}} ${{c.metric}} ${{c.title}}`, x0: cardX, y0: cardY, x1: cardX + cardW, y1: cardY + cardH }});
  }}
  for (const d of DIMENSION_CUES) {{
    if (t < d.t0 || t > d.t1) continue;
    const grow = eo(seg(t, d.t0, d.t0 + 0.30)), fadeOut = 1 - seg(t, d.t1 - 0.16, d.t1);
    const alpha = clamp(Math.min(grow, fadeOut), 0, 1);
    const pL = projectToScreen(anchors.plugLeft, camera, w, h), pR = projectToScreen(anchors.plugRight, camera, w, h);
    if (!pL.visible || !pR.visible) continue;
    const x1 = clamp(pL.x, 86, w - 86), y1 = clamp(pL.y - 12, 420, 1085);
    const x2 = clamp(lerp(x1, pR.x, grow), 86, w - 86), y2 = clamp(lerp(y1, pR.y - 12, grow), 420, 1085);
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = '{acc_hud}'; ctx.lineWidth = 2.8; ctx.beginPath();
    ctx.moveTo(x1, y1 - 12); ctx.lineTo(x1, y1 + 12); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.moveTo(x2, y2 - 12); ctx.lineTo(x2, y2 + 12); ctx.stroke();
    const midX = (x1 + x2) / 2, midY = (y1 + y2) / 2;
    ctx.font = `700 21px ${{FONT_MONO}}`; const tw = ctx.measureText(d.label).width + 28;
    ctx.fillStyle = 'rgba(13, 14, 16, 0.92)'; drawRoundedRect(ctx, midX - tw / 2, midY - 20, tw, 40, 8); ctx.fill();
    ctx.strokeStyle = '{acc_hud}'; ctx.lineWidth = 1.4; ctx.stroke();
    ctx.fillStyle = '#f1efe9'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(d.label, midX, midY); ctx.restore();
    texts.push({{ id: `dim_${{d.id}}`, text: d.label, x0: midX - tw / 2, y0: midY - 20, x1: midX + tw / 2, y1: midY + 20 }});
  }}
  const chunk = KARAOKE_CHUNKS.find(c => t >= c.t0 && t <= c.t1);
  if (chunk && chunk.words.length) {{
    ctx.save();
    const capY = 1248, baseFont = `800 54px ${{FONT_SANS}}`, activeFont = `900 58px ${{FONT_SANS}}`;
    let activeIdx = chunk.words.findIndex(wd => t >= wd.t0 && t <= wd.t1);
    if (activeIdx === -1) {{
      let bestDist = Infinity;
      chunk.words.forEach((wd, idx) => {{ const d = Math.abs(t - (wd.t0 + wd.t1) * 0.5); if (d < bestDist) {{ bestDist = d; activeIdx = idx; }} }});
    }}
    let gap = 16;
    let widths = chunk.words.map((wd, idx) => {{ ctx.font = idx === activeIdx ? activeFont : baseFont; return ctx.measureText(wd.text).width; }});
    let totalW = widths.reduce((a, b) => a + b, 0) + gap * (chunk.words.length - 1);
    const maxChunkW = w - 140, fitScale = totalW > maxChunkW ? maxChunkW / totalW : 1.0;
    const fittedBaseFont = `800 ${{Math.round(54 * fitScale)}}px ${{FONT_SANS}}`, fittedActiveFont = `900 ${{Math.round(58 * fitScale)}}px ${{FONT_SANS}}`;
    if (fitScale < 1.0) {{
      gap = Math.round(gap * fitScale);
      widths = chunk.words.map((wd, idx) => {{ ctx.font = idx === activeIdx ? fittedActiveFont : fittedBaseFont; return ctx.measureText(wd.text).width; }});
      totalW = widths.reduce((a, b) => a + b, 0) + gap * (chunk.words.length - 1);
    }}
    ctx.fillStyle = 'rgba(10, 12, 16, 0.76)'; drawRoundedRect(ctx, w / 2 - totalW / 2 - 28, capY - 42, totalW + 56, 84, 16); ctx.fill();
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.shadowColor = 'rgba(0, 0, 0, 0.90)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 3;
    let curX = w / 2 - totalW / 2;
    chunk.words.forEach((wd, idx) => {{
      const isActive = idx === activeIdx;
      ctx.font = isActive ? fittedActiveFont : fittedBaseFont; ctx.lineWidth = isActive ? 8 : 7; ctx.strokeStyle = 'rgba(8, 10, 14, 0.96)';
      ctx.strokeText(wd.text, curX, capY); ctx.fillStyle = isActive ? '{acc_hud}' : '#f1efe9'; ctx.fillText(wd.text, curX, capY);
      curX += widths[idx] + gap;
    }});
    ctx.restore();
  }}
  return texts;
}}
function lerp(a, b, t) {{ return a + (b - a) * t; }}
""")

    with open(os.path.join(src_dir, "parts.js"), "w", encoding="utf-8") as f:
        f.write(f"""import * as THREE from 'three';

export function createMaterials(maps = {{}}) {{
  const brushedN = maps.brushedNormal || null;
  const grainN = maps.grainNormal || null;
  const roughM = maps.metalRoughness || null;
  return {{
    glassShell: new THREE.MeshPhysicalMaterial({{
      color: '{glass_col}', metalness: 0.06, roughness: 0.10, clearcoat: 1.0, clearcoatRoughness: 0.06,
      ior: 1.5, envMapIntensity: 1.75, transparent: true, opacity: 0.22, depthWrite: false,
    }}),
    steelFrame: new THREE.MeshStandardMaterial({{
      color: '{frame_col}', roughness: 0.28, metalness: 0.92, envMapIntensity: 1.45,
      normalMap: brushedN, normalScale: new THREE.Vector2(0.32, 0.32), roughnessMap: roughM,
    }}),
    darkCore: new THREE.MeshStandardMaterial({{
      color: 0x3b4656, roughness: 0.42, metalness: 0.82, envMapIntensity: 1.30,
      normalMap: grainN, normalScale: new THREE.Vector2(0.28, 0.28), roughnessMap: roughM,
    }}),
    accentOne: new THREE.MeshPhysicalMaterial({{
      color: '{acc1}', roughness: 0.28, metalness: 0.62, clearcoat: 0.35, clearcoatRoughness: 0.18,
      envMapIntensity: 1.40, normalMap: grainN, normalScale: new THREE.Vector2(0.24, 0.24),
      emissive: new THREE.Color('{acc1}'), emissiveIntensity: 0.22,
    }}),
    accentTwo: new THREE.MeshPhysicalMaterial({{
      color: '{acc2}', roughness: 0.24, metalness: 0.54, clearcoat: 0.42, clearcoatRoughness: 0.16,
      envMapIntensity: 1.45, normalMap: brushedN, normalScale: new THREE.Vector2(0.26, 0.26),
      emissive: new THREE.Color('{acc2}'), emissiveIntensity: 0.32,
    }}),
    brassGold: new THREE.MeshStandardMaterial({{
      color: 0xf6be45, roughness: 0.22, metalness: 0.94, envMapIntensity: 1.55,
      normalMap: brushedN, normalScale: new THREE.Vector2(0.30, 0.30), roughnessMap: roughM,
    }}),
    vectorMat: new THREE.MeshStandardMaterial({{
      color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.30, transparent: true, opacity: 0.0,
    }}),
  }};
}}

export function buildMechanism(mats) {{
  const root = new THREE.Group();
  const mode = '{spec["archetype"]}';
  const parts = {{ mode, items: [], springs: [], blades: [], pins: [], needles: [] }};

  // Translucent cutaway housing enclosure
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.042, 14, 36), mats.steelFrame);
  const sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.60, 0.60, 0.36, 30, 1, true), mats.glassShell);
  sleeve.rotation.x = Math.PI / 2;
  root.add(ring, sleeve);

  const coreHub = new THREE.Group();
  root.add(coreHub);
  parts.coreHub = coreHub;

  if (mode === 'iris_blades') {{
    for (let i = 0; i < 8; i++) {{
      const a = (i / 8) * Math.PI * 2;
      const pv = new THREE.Group();
      pv.position.set(Math.cos(a) * 0.44, Math.sin(a) * 0.44, (i % 2) * 0.014);
      pv.rotation.z = a;
      const leaf = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.14, 0.018), i % 2 ? mats.accentOne : mats.accentTwo);
      leaf.position.set(-0.22, 0.04, 0);
      const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.08, 12), mats.brassGold);
      pin.rotation.x = Math.PI / 2;
      pv.add(leaf, pin);
      coreHub.add(pv);
      parts.blades.push(pv);
    }}
  }} else if (mode === 'pin_tumbler') {{
    const plug = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.92, 24), mats.glassShell);
    plug.rotation.z = Math.PI / 2; plug.position.set(0.0, -0.10, 0.0);
    const keyBlade = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.14, 0.05), mats.brassGold);
    keyBlade.position.set(-0.65, -0.12, 0.0);
    coreHub.add(plug, keyBlade);
    parts.keyBlade = keyBlade; parts.plug = plug;
    for (let i = 0; i < 5; i++) {{
      const x = -0.32 + i * 0.16;
      const keyPin = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.14 + (i % 3) * 0.04, 14), mats.brassGold);
      const drvPin = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.16, 14), mats.accentTwo);
      const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.024, 0.16, 10), mats.steelFrame);
      coreHub.add(keyPin, drvPin, sp);
      parts.pins.push({{ keyPin, drvPin, sp, x, rest: -0.02 - (i % 3) * 0.03 }});
    }}
  }} else if (mode === 'toaster_carriage') {{
    const rack = new THREE.Group();
    const bread1 = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.44, 0.10), mats.brassGold);
    bread1.position.set(0.0, 0.22, -0.10);
    const bread2 = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.44, 0.10), mats.brassGold);
    bread2.position.set(0.0, 0.22, 0.10);
    const steelBar = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.055, 0.34), mats.steelFrame);
    rack.add(bread1, bread2, steelBar);
    coreHub.add(rack);
    parts.rack = rack;
    const coil = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.14, 20), mats.accentTwo);
    coil.position.set(0.0, -0.34, 0.0);
    const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.44, 12), mats.steelFrame);
    sp.position.set(-0.34, -0.14, 0.0);
    coreHub.add(coil, sp);
    parts.coil = coil; parts.springs.push(sp);
  }} else if (mode === 'eddy_cup') {{
    const magnet = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.14, 0.14), mats.accentTwo);
    const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.16, 28, 1, true), mats.accentOne);
    cup.rotation.x = Math.PI / 2; cup.position.z = 0.08;
    const needle = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.036, 0.04), mats.brassGold);
    needle.position.set(0.18, 0.0, 0.20);
    const needleGroup = new THREE.Group(); needleGroup.add(needle);
    coreHub.add(magnet, cup, needleGroup);
    parts.magnet = magnet; parts.needleGroup = needleGroup;
  }} else if (mode === 'four_bar_wiper') {{
    const crank = new THREE.Group(); crank.position.set(-0.28, -0.22, 0.0);
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.08, 22), mats.accentOne); disc.rotation.x = Math.PI / 2;
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.05, 0.07), mats.brassGold); arm.position.set(0.08, 0.0, 0.05);
    crank.add(disc, arm);
    const wiperPivot = new THREE.Group(); wiperPivot.position.set(0.26, -0.22, 0.04);
    const blade = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.68, 0.05), mats.accentTwo); blade.position.set(0.0, 0.34, 0.0);
    wiperPivot.add(blade);
    const rod = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.038, 0.04), mats.steelFrame); rod.position.set(0.0, -0.10, 0.08);
    coreHub.add(crank, wiperPivot, rod);
    parts.crank = crank; parts.wiperPivot = wiperPivot; parts.rod = rod;
  }} else if (mode === 'toggle_click') {{
    const shaft = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.96, 0.14), mats.glassShell);
    const cube = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.16, 0.11), mats.accentTwo);
    cube.position.set(0.0, 0.08, 0.0);
    const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.36, 14), mats.steelFrame);
    sp.position.set(0.0, -0.24, 0.0);
    coreHub.add(shaft, cube, sp);
    parts.cube = cube; parts.springs.push(sp);
  }} else {{
    // siphon_float / lead_screw_jack / winding_rotor / bellows_capillary
    const rotor = new THREE.Group();
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.06, 0.12), mats.steelFrame);
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.15, 22, 18), mats.accentTwo);
    ball.position.set(0.32, 0.0, 0.0);
    const plug = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.24, 18), mats.brassGold);
    plug.position.set(-0.32, -0.12, 0.0);
    rotor.add(bar, ball, plug);
    coreHub.add(rotor);
    parts.rotor = rotor; parts.ball = ball; parts.plug = plug;
  }}

  const vectorGroup = new THREE.Group();
  const shaftV = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.26, 12), mats.vectorMat);
  shaftV.position.y = 0.13;
  const coneV = new THREE.Mesh(new THREE.ConeGeometry(0.044, 0.095, 14), mats.vectorMat);
  coneV.position.y = 0.30;
  vectorGroup.add(shaftV, coneV);
  vectorGroup.position.set(0.38, -0.08, 0.22);
  vectorGroup.visible = false;
  root.add(vectorGroup);
  parts.vectorGroup = vectorGroup;

  const anchors = {{
    partA: new THREE.Object3D(), housing: new THREE.Object3D(), partB: new THREE.Object3D(),
    partC: new THREE.Object3D(), partD: new THREE.Object3D(), plugLeft: new THREE.Object3D(), plugRight: new THREE.Object3D(),
  }};
  anchors.partA.position.set(0.0, 0.14, 0.16);
  anchors.housing.position.set(-0.42, 0.22, 0.14);
  anchors.partB.position.set(0.0, -0.02, 0.16);
  anchors.partC.position.set(0.24, -0.06, 0.16);
  anchors.partD.position.set(-0.12, -0.16, 0.16);
  anchors.plugLeft.position.set(-0.38, -0.04, 0.18);
  anchors.plugRight.position.set(0.38, -0.04, 0.18);
  root.add(anchors.partA, anchors.housing, anchors.partB, anchors.partC, anchors.partD, anchors.plugLeft, anchors.plugRight);

  root.traverse(obj => {{
    if (obj.isMesh) {{
      const isGlass = obj.material && obj.material.transparent;
      obj.castShadow = !isGlass;
      obj.receiveShadow = true;
    }}
  }});

  return {{ root, parts, anchors }};
}}
""")

    with open(os.path.join(src_dir, "main.js"), "w", encoding="utf-8") as f:
        f.write("""import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildMechanism, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl'), hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080, H = window.innerHeight || 1920;
hudCanvas.width = W; hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, accentGlow, post, maps } = await createStudioScene(glCanvas, W, H);
const mats = createMaterials(maps);
const assembly = buildMechanism(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 1.9, tBeat3 = SECS[2]?.t ?? 5.2, tBeat4 = SECS[3]?.t ?? 9.2, tBeat5 = SECS[4]?.t ?? 13.0;
const camTrack = track([
  [0.00, [0.78, 0.56, 3.05, 0.00, 0.04, 0.00, 36]],
  [0.85, [-0.36, 0.34, 2.70, 0.00, 0.02, 0.00, 36]],
  [tBeat2, [-0.42, 0.22, 2.50, 0.00, 0.00, 0.00, 36]],
  [tBeat3, [0.34, 0.06, 2.05, 0.00, -0.02, 0.02, 36]],
  [tBeat4, [-0.14, 0.00, 1.96, 0.00, -0.04, 0.02, 36]],
  [tBeat5, [0.46, 0.14, 2.42, 0.04, -0.02, 0.00, 36]],
  [DUR, [0.78, 0.56, 3.05, 0.00, 0.04, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;
window.EV = [
  { t: 0.04, type: 'click', pan: 0.0, gain: 0.82 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'clink', pan: 0.0, gain: 0.84 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'snap', pan: 0.0, gain: 0.88 },
  { t: tBeat5 + 0.06, type: 'spring', pan: 0.0, gain: 0.94 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);
  const p = assembly.parts;
  const loopPhase = DUR > 0 ? (t / DUR) : 0;
  const twoPiPhase = loopPhase * Math.PI * 2;
  const openPulse = Math.sin(seg(t, 0.0, 1.1) * Math.PI);
  const engage = eio(seg(t, tBeat4, tBeat5 - 0.1)) * (1 - seg(t, DUR - 0.55, DUR));
  const finalTrip = eo(seg(t, tBeat5 - 0.05, tBeat5 + 0.45)) * (1 - seg(t, DUR - 0.55, DUR));
  const act = Math.max(openPulse * 0.8, finalTrip);

  if (p.mode === 'iris_blades') {
    p.blades.forEach((b, i) => { b.rotation.z = (i / 8) * Math.PI * 2 + lerp(0.0, 0.62, act); });
    p.coreHub.rotation.z = twoPiPhase * 1.0;
  } else if (p.mode === 'pin_tumbler') {
    const keyIn = Math.max(Math.sin(seg(t, 0.0, 1.2) * Math.PI) * 0.7, eio(seg(t, tBeat3 + 0.3, tBeat5 + 0.3))) * (1 - seg(t, DUR - 0.55, DUR));
    p.keyBlade.position.x = lerp(-0.72, 0.02, keyIn);
    p.pins.forEach((pn, idx) => {
      const lift = keyIn * (0.09 + (idx % 2) * 0.03);
      pn.keyPin.position.set(pn.x, pn.rest + lift, 0.0);
      pn.drvPin.position.set(pn.x, pn.rest + 0.18 + lift, 0.0);
      pn.sp.position.set(pn.x, 0.30 + lift * 0.4, 0.0);
    });
    p.coreHub.rotation.x = finalTrip * 0.65;
  } else if (p.mode === 'toaster_carriage') {
    const downAmt = Math.sin(seg(t, 0.0, 0.9) * Math.PI) * 0.45 + eio(seg(t, 0.9, tBeat5 - 0.1)) * (1 - finalTrip);
    const loopReset = 1 - seg(t, DUR - 0.55, DUR);
    const amt = clamp(downAmt * loopReset, 0, 1);
    p.rack.position.y = lerp(0.28, -0.18, amt);
    mats.accentTwo.emissiveIntensity = amt * 0.85;
    p.springs.forEach(s => { s.scale.y = lerp(1.15, 0.55, amt); });
  } else if (p.mode === 'eddy_cup') {
    p.magnet.rotation.z = twoPiPhase * (8 + Math.round(engage * 2));
    p.needleGroup.rotation.z = lerp(-0.85, 0.85, act);
  } else if (p.mode === 'four_bar_wiper') {
    const ang = twoPiPhase * 6.0;
    p.crank.rotation.z = ang;
    p.wiperPivot.rotation.z = Math.sin(ang) * 0.68;
    p.rod.position.x = Math.cos(ang) * 0.12;
  } else if (p.mode === 'toggle_click') {
    p.cube.rotation.z = lerp(0.0, 0.36, act);
    p.cube.position.x = lerp(0.0, 0.08, act);
    p.coreHub.rotation.z = lerp(-0.12, 0.18, act);
  } else if (p.rotor) {
    p.rotor.rotation.z = Math.sin(twoPiPhase * 5.0) * 0.42 + finalTrip * 0.35;
  }

  mats.accentTwo.emissiveIntensity = lerp(0.32, 0.78, act);
  accentGlow.intensity = lerp(0.35, 0.90, act);
  const vecVis = seg(t, tBeat4 + 0.2, tBeat5 + 0.3) * (1 - seg(t, DUR - 0.5, DUR));
  assembly.parts.vectorGroup.visible = vecVis > 0.02;
  mats.vectorMat.opacity = 0.95 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov; camera.position.set(cx, cy, cz); camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix(); camera.updateMatrixWorld(true); assembly.root.updateMatrixWorld(true);
  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, t >= tBeat4 - 0.1, t >= tBeat5 - 0.1 && t < DUR - 0.5);
}

window.LOOP_SNAPSHOT = t => {
  updateSceneAndHud(t);
  return {
    cam: camTrack(t),
    hubRot: [assembly.parts.coreHub.rotation.x, assembly.parts.coreHub.rotation.y, assembly.parts.coreHub.rotation.z],
    rotorRot: assembly.parts.rotor ? assembly.parts.rotor.rotation.z : 0,
    crankRot: assembly.parts.crank ? assembly.parts.crank.rotation.z : 0,
  };
};
window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
""")

    return proj_dir


def generate_and_stage_topic(spec, dry_run=False):
    if dry_run:
        print(f"  [DRY-RUN] would generate & stage {spec['slug']} ({spec['core_principle']})")
        return os.path.join(PROJECTS_DIR, spec["slug"])
    return _write_project_files(spec)
