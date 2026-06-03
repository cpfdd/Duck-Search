GAZETTEER = {
    "bab el-mandeb": {"lon": 43.3386, "lat": 12.6235, "precision": "vague_region"},
    "bab al-mandab": {"lon": 43.3386, "lat": 12.6235, "precision": "vague_region"},
    "al hudaydah": {"lon": 42.9545, "lat": 14.7978, "precision": "poi"},
    "djibouti port": {"lon": 43.1388, "lat": 11.6025, "precision": "poi"},
    "gulf coast lng facility": {"lon": -93.2174, "lat": 30.2266, "precision": "vague_region"},
    "red sea": {"lon": 41.2, "lat": 16.1, "precision": "vague_region"},
    "port of odessa": {"lon": 30.7233, "lat": 46.4825, "precision": "poi"},
    "kharkiv": {"lon": 36.2304, "lat": 49.9935, "precision": "city"},
}


def geocode_location_text(location_text: str) -> dict | None:
    key = location_text.strip().lower()
    return GAZETTEER.get(key)
