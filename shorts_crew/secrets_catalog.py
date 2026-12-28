from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EarthSecret:
    title: str
    place_name: str
    coordinates_label: str
    lat: float
    lon: float
    zoom: int
    region: str
    pillar: str
    hook: str
    mystery_line: str
    detail_line: str
    explanation_line: str
    visual_query: str
    on_screen_hook: str
    keywords: tuple[str, ...]


EARTH_SECRETS_CATALOG: list[EarthSecret] = [
    EarthSecret(
        title="The Giant Eye of the Sahara Visible From Space",
        place_name="Richat Structure",
        coordinates_label="21.1240° N, 11.4016° W",
        lat=21.1240,
        lon=-11.4016,
        zoom=10,
        region="Mauritania, Sahara Desert",
        pillar="Unexplained shapes visible only from space",
        hook="Zoom into Mauritania on Google Earth and you will see a massive blue eye staring back at space.",
        mystery_line="It stretches nearly 40 kilometers wide — so huge that early astronauts used it as a landmark from orbit.",
        detail_line="At first, scientists thought it was a giant asteroid crater punched straight into the desert.",
        explanation_line="Today geologists say erosion peeled back an ancient rock dome, exposing rings over 100 million years old.",
        visual_query="richat structure eye of the sahara satellite",
        on_screen_hook="A 40 KM EYE IN THE SAHARA",
        keywords=("sahara", "richat structure", "google earth", "space", "mystery"),
    ),
    EarthSecret(
        title="Point Nemo: The Loneliest Spot on Planet Earth",
        place_name="Point Nemo",
        coordinates_label="48.8767° S, 123.3933° W",
        lat=-48.8767,
        lon=-123.3933,
        zoom=4,
        region="South Pacific Ocean",
        pillar="Forgotten, restricted, and remote places on Earth",
        hook="This empty blue dot in the Pacific is so far from land that astronauts are often closer than any human.",
        mystery_line="The nearest coastline is 2,688 kilometers away — with nothing but deep ocean in every direction.",
        detail_line="That is why space agencies secretly use this exact zone as a spacecraft cemetery.",
        explanation_line="Hundreds of retired satellites and space stations rest kilometers below the waves right here.",
        visual_query="deep pacific ocean satellite view remote",
        on_screen_hook="CLOSER TO SPACE THAN LAND",
        keywords=("point nemo", "pacific ocean", "spacecraft cemetery", "google earth", "remote"),
    ),
    EarthSecret(
        title="The Bleeding Glacier Hidden in Antarctica",
        place_name="Blood Falls",
        coordinates_label="77.7219° S, 162.2739° E",
        lat=-77.7219,
        lon=162.2739,
        zoom=13,
        region="Taylor Glacier, Antarctica",
        pillar="Real science behind bizarre satellite anomalies",
        hook="From above, a pure white glacier in Antarctica looks like it is actively bleeding dark red.",
        mystery_line="The crimson waterfall pours straight out of Taylor Glacier into the frozen valley below.",
        detail_line="For decades, explorers argued over whether strange algae was turning the ice red.",
        explanation_line="It is actually trapped, iron-rich saltwater buried for over a million years that turns rust red on contact with air.",
        visual_query="antarctica glacier ice satellite",
        on_screen_hook="ANTARCTICA'S BLEEDING GLACIER",
        keywords=("blood falls", "antarctica", "glacier", "google earth", "science mystery"),
    ),
    EarthSecret(
        title="The Door to Hell: A Crater Burning for 50+ Years",
        place_name="Darvaza Gas Crater",
        coordinates_label="40.2526° N, 58.4397° E",
        lat=40.2526,
        lon=58.4397,
        zoom=15,
        region="Karakum Desert, Turkmenistan",
        pillar="Hidden desert, island & ocean coordinates",
        hook="Zoom into the middle of this desert and you will spot a glowing pit that has burned nonstop since 1971.",
        mystery_line="Locals nicknamed it the Door to Hell — nearly 70 meters wide and glowing bright orange at night.",
        detail_line="Engineers reportedly lit the natural gas leak expecting it to burn itself out in a few weeks.",
        explanation_line="More than fifty years later, the flames are still roaring inside the Karakum Desert.",
        visual_query="desert crater fire night aerial",
        on_screen_hook="BURNING NONSTOP SINCE 1971",
        keywords=("darvaza", "door to hell", "turkmenistan", "desert", "google earth"),
    ),
    EarthSecret(
        title="Desert Breath: The Mysterious Giant Spiral in Egypt",
        place_name="Desert Breath",
        coordinates_label="27.3806° N, 33.6319° E",
        lat=27.3806,
        lon=33.6319,
        zoom=15,
        region="Eastern Desert, Egypt",
        pillar="Unexplained shapes visible only from space",
        hook="People zooming over Egypt on Google Earth keep freaking out over this alien-looking spiral in the sand.",
        mystery_line="Two interlocking arms made of giant sand cones and sunken craters cover 100,000 square meters.",
        detail_line="Without context, it looks like a massive signal left behind in the middle of nowhere.",
        explanation_line="It is actually a real land-art monument built in 1997 to slowly erode back into the Sahara.",
        visual_query="egypt desert aerial spiral pattern",
        on_screen_hook="STRANGE SPIRAL IN EGYPT",
        keywords=("desert breath", "egypt", "spiral", "google earth", "hidden place"),
    ),
    EarthSecret(
        title="The Great Blue Hole: A Perfect Abyss in the Ocean",
        place_name="Great Blue Hole",
        coordinates_label="17.3160° N, 87.5351° W",
        lat=17.3160,
        lon=-87.5351,
        zoom=14,
        region="Lighthouse Reef, Belize",
        pillar="Hidden desert, island & ocean coordinates",
        hook="Look at this almost-perfect dark circle punched straight into turquoise ocean water.",
        mystery_line="It drops 124 meters straight down and is wide enough to spot effortlessly from satellite imagery.",
        detail_line="Beneath the surface, divers found towering stalactites formed when this spot was dry land.",
        explanation_line="As Ice Age sea levels rose, the ancient limestone cave roof collapsed into the abyss you see today.",
        visual_query="great blue hole belize aerial satellite",
        on_screen_hook="A 124M OCEAN ABYSS",
        keywords=("great blue hole", "belize", "ocean sinkhole", "google earth", "space"),
    ),
    EarthSecret(
        title="Lake Natron: The Red Lake That Looks Like Another Planet",
        place_name="Lake Natron",
        coordinates_label="2.4167° S, 36.0000° E",
        lat=-2.4167,
        lon=36.0000,
        zoom=11,
        region="Northern Tanzania",
        pillar="Real science behind bizarre satellite anomalies",
        hook="Zoom into northern Tanzania and the ground suddenly turns bright blood red.",
        mystery_line="Lake Natron is so alkaline and salty that it looks like something straight off Mars.",
        detail_line="Temperatures can climb past 40 degrees Celsius, making the water harsh for almost every creature.",
        explanation_line="Tiny salt-loving microbes dye the lake red — yet millions of flamingos still safely nest along its edge.",
        visual_query="lake natron tanzania red aerial",
        on_screen_hook="TANZANIA'S ALIEN RED LAKE",
        keywords=("lake natron", "tanzania", "red lake", "google earth", "mystery"),
    ),
    EarthSecret(
        title="The Badlands Guardian: A Giant Face Carved in Canada",
        place_name="Badlands Guardian",
        coordinates_label="50.0101° N, 110.1130° W",
        lat=50.0101,
        lon=-110.1130,
        zoom=14,
        region="Alberta, Canada",
        pillar="Unexplained shapes visible only from space",
        hook="Zoom into southern Alberta and the desert hills literally turn into a giant human profile.",
        mystery_line="Complete with a nose, brow, and what looks like a straight earpiece line running into the side.",
        detail_line="Internet explorers swore someone secretly carved a massive monument into the badlands.",
        explanation_line="In reality, wind and rain sculpted the valley naturally — and the 'wire' is just a gravel oil road.",
        visual_query="alberta badlands aerial canyon",
        on_screen_hook="A GIANT FACE IN CANADA",
        keywords=("badlands guardian", "canada", "google earth", "hidden face", "mystery"),
    ),
]


def find_secret_by_title(title: str) -> EarthSecret | None:
    needle = title.lower().strip()
    for secret in EARTH_SECRETS_CATALOG:
        if secret.title.lower() == needle or secret.place_name.lower() in needle or needle in secret.title.lower():
            return secret
    return None
