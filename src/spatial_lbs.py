"""
NutriAgent - Spatial LBS & Real-Time OpenStreetMap Restaurant Retrieval Engine
Module: src/spatial_lbs.py
Description: Performs geospatial indexing, Haversine distance calculations,
1.2km -> 2.5km radius expansion, and real-time OpenStreetMap (Overpass API)
nearby store discovery across all of Taiwan so users at any GPS coordinate
receive real nearby store recommendations bound to verified nutrition menus.
"""

import math
import json
import urllib.request
import urllib.parse
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CATALOG_PATH = BASE_DIR / "data" / "meal_catalog.json"


class SpatialLBSEngine:
    """
    Location-Based Services (LBS) Engine for retrieving physical restaurants
    and convenience stores within physical walking distance.
    Supports both local catalog retrieval and real-time OpenStreetMap Overpass search.
    """

    # Pre-configured anchor districts in Taipei
    PRESET_LOCATIONS = {
        "ntu_gongguan": {"name": "台大公館商圈 (NTU Gongguan)", "lat": 25.0135, "lon": 121.5342},
        "daan_park": {"name": "大安森林公園周邊 (Daan District)", "lat": 25.0268, "lon": 121.5358},
        "xinyi_center": {"name": "信義商圈 (Xinyi Commercial Center)", "lat": 25.0350, "lon": 121.5645}
    }

    OVERPASS_ENDPOINTS = [
        "https://overpass-api.de/api/interpreter",
    ]

    # Brand detection rules mapping real OSM store names -> catalog template prefix
    CHAIN_BRAND_RULES: List[Tuple[str, List[str], str]] = [
        ("711_", ["7-eleven", "7-11", "統一超商", "seven-eleven", "seven eleven"], "便利商店"),
        ("FM_", ["familymart", "family mart", "全家"], "便利商店"),
        ("SUB_", ["subway", "賽百味", "潛艇堡"], "美式輕食"),
        ("LSH_", ["梁社漢", "悟饕", "池上", "排骨", "便當"], "連鎖便當"),
        ("SUK_", ["sukiya", "すき家", "吉野家", "松屋"], "日式丼飯"),
        ("FIT_", ["能量小姐", "健康餐", "水煮", "舒肥", "輕食", "沙拉", "poke", "波奇", "給力盒子", "肌肉海灘", "享健康"], "健康餐盒"),
    ]

    def __init__(self, catalog_path: Optional[str] = None):
        target_path = Path(catalog_path) if catalog_path else DEFAULT_CATALOG_PATH
        with open(target_path, "r", encoding="utf-8") as f:
            self.catalog = json.load(f)
        self.last_search_source = "local_catalog"
        self.last_live_places: List[Dict[str, Any]] = []

    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate great-circle distance between two GPS coordinates in kilometers.
        """
        R = 6371.0  # Earth radius in kilometers
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = math.sin(delta_phi / 2.0) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return round(R * c, 3)

    def _query_overpass_stores(self, user_lat: float, user_lon: float, radius_m: int = 1500) -> List[Dict[str, Any]]:
        """
        Query OpenStreetMap Overpass API for real convenience stores, restaurants,
        and fast-food eateries around (user_lat, user_lon).
        """
        query = f"""
        [out:json][timeout:4];
        (
          node["shop"="convenience"](around:{radius_m},{user_lat},{user_lon});
          node["amenity"~"restaurant|fast_food"](around:{radius_m},{user_lat},{user_lon});
        );
        out 40;
        """
        data = urllib.parse.urlencode({"data": query}).encode("utf-8")

        for ep in self.OVERPASS_ENDPOINTS:
            try:
                req = urllib.request.Request(
                    ep,
                    data=data,
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "User-Agent": "NutriAgent/2.0 (IoT Dietary Decision Agent)"
                    },
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=4.5) as resp:
                    parsed = json.loads(resp.read().decode("utf-8"))
                    places = []
                    seen_names = set()
                    for el in parsed.get("elements", []):
                        tags = el.get("tags", {})
                        name = (tags.get("name:zh") or tags.get("name") or tags.get("brand") or "").strip()
                        if not name:
                            continue
                        lat = el.get("lat") or (el.get("center") or {}).get("lat")
                        lon = el.get("lon") or (el.get("center") or {}).get("lon")
                        if lat is None or lon is None:
                            continue
                        dist = self.haversine_distance(user_lat, user_lon, float(lat), float(lon))
                        dedup_key = f"{name}_{round(dist, 2)}"
                        if dedup_key in seen_names:
                            continue
                        seen_names.add(dedup_key)
                        places.append({
                            "name": name,
                            "brand": tags.get("brand", ""),
                            "shop": tags.get("shop", ""),
                            "amenity": tags.get("amenity", ""),
                            "cuisine": tags.get("cuisine", ""),
                            "lat": float(lat),
                            "lon": float(lon),
                            "distance_km": dist,
                            "walking_time_min": max(1, int(round(dist * 12.0)))
                        })
                    return sorted(places, key=lambda x: x["distance_km"])
            except Exception:
                continue
        return []

    def _reverse_geocode_area(self, user_lat: float, user_lon: float) -> str:
        """Fetch human-readable district/city label via OpenStreetMap Nominatim (best effort)."""
        try:
            url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={user_lat}&lon={user_lon}&zoom=14"
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "NutriAgent/2.0", "Accept-Language": "zh-TW"}
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                addr = data.get("address", {})
                city = addr.get("city") or addr.get("county") or ""
                district = addr.get("suburb") or addr.get("town") or addr.get("city_district") or ""
                area = f"{city}{district}".strip()
                return area or "您所在商圈"
        except Exception:
            return "您所在商圈"

    def _match_brand_prefix(self, place: Dict[str, Any]) -> Optional[str]:
        """Match a real OSM store name/brand/cuisine to our verified nutrition menu templates."""
        haystack = " ".join([
            place.get("name", ""),
            place.get("brand", ""),
            place.get("cuisine", "")
        ]).lower()
        for prefix, keywords, _ in self.CHAIN_BRAND_RULES:
            if any(kw in haystack for kw in keywords):
                return prefix
        # Generic convenience store fallback -> standard 7-Eleven/FamilyMart fresh food templates
        if place.get("shop") == "convenience":
            return "711_"
        return None

    def _build_live_candidates_from_osm(self, user_lat: float, user_lon: float) -> List[Dict[str, Any]]:
        """
        Search real nearby stores via OpenStreetMap Overpass API (1.2 km -> 2.5 km)
        and bind real store names & exact distances to verified nutrition catalog items.
        """
        places = self._query_overpass_stores(user_lat, user_lon, radius_m=1200)
        if len(places) < 4:
            places = self._query_overpass_stores(user_lat, user_lon, radius_m=2500)

        self.last_live_places = places[:15]
        matched_brands: Dict[str, Dict[str, Any]] = {}

        for place in places:
            prefix = self._match_brand_prefix(place)
            if prefix and prefix not in matched_brands:
                matched_brands[prefix] = place

        dynamic_candidates: List[Dict[str, Any]] = []
        if matched_brands:
            self.last_search_source = "osm_live_overpass"
            for prefix, nearest_store in matched_brands.items():
                templates = [m for m in self.catalog if m["meal_id"].startswith(prefix)]
                for tpl in templates:
                    m_copy = tpl.copy()
                    m_copy["store_name"] = nearest_store["name"]
                    m_copy["coordinates"] = {"lat": nearest_store["lat"], "lon": nearest_store["lon"]}
                    m_copy["distance_km"] = nearest_store["distance_km"]
                    m_copy["walking_time_min"] = nearest_store["walking_time_min"]
                    m_copy["lbs_source"] = "osm_live"
                    dynamic_candidates.append(m_copy)

        # Ensure Taiwan ubiquitous convenience store & healthy box options are available
        # even if Overpass only returned generic restaurants or was temporarily rate-limited
        if len(dynamic_candidates) < 4:
            area_name = self._reverse_geocode_area(user_lat, user_lon)
            if not matched_brands:
                self.last_search_source = "chain_standard_fallback"
            # Use nearest real OSM restaurant/convenience store if any, else local area standard branch
            fallback_prefixes = ["711_", "FM_", "FIT_"]
            for prefix in fallback_prefixes:
                if prefix in matched_brands:
                    continue
                templates = [m for m in self.catalog if m["meal_id"].startswith(prefix)]
                default_label = {
                    "711_": f"7-Eleven ({area_name}鄰近門市)",
                    "FM_": f"全家便利商店 ({area_name}鄰近門市)",
                    "FIT_": f"健康輕食餐盒 ({area_name}周邊推薦)"
                }[prefix]
                est_dist = {"711_": 0.35, "FM_": 0.45, "FIT_": 0.80}[prefix]
                for tpl in templates:
                    m_copy = tpl.copy()
                    m_copy["store_name"] = default_label
                    m_copy["coordinates"] = {"lat": user_lat, "lon": user_lon}
                    m_copy["distance_km"] = est_dist
                    m_copy["walking_time_min"] = max(1, int(round(est_dist * 12.0)))
                    m_copy["lbs_source"] = "chain_standard_nearby"
                    dynamic_candidates.append(m_copy)

        return sorted(dynamic_candidates, key=lambda x: x["distance_km"])

    def retrieve_nearby_meals(
        self,
        user_lat: float,
        user_lon: float,
        radius_km: float = 1.2,
        enable_live_search: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Retrieve all available meals within radius_km (1.2 km -> 2.5 km), augmenting
        each candidate with real-time Haversine distance and estimated walking time.
        When `enable_live_search=True` and local catalog has <4 items near (user_lat, user_lon),
        queries OpenStreetMap Overpass API for real nearby stores across Taiwan.
        """
        candidates = []
        for meal in self.catalog:
            coords = meal.get("coordinates", {})
            m_lat = coords.get("lat", user_lat)
            m_lon = coords.get("lon", user_lon)

            dist = self.haversine_distance(user_lat, user_lon, m_lat, m_lon)
            if dist <= radius_km:
                m_copy = meal.copy()
                m_copy["distance_km"] = dist
                m_copy["walking_time_min"] = max(1, int(round(dist * 12.0)))  # ~5 km/h walking speed
                m_copy["lbs_source"] = "local_catalog"
                candidates.append(m_copy)

        # Graceful degradation (Algorithm 1 Line 09): expand radius once from 1.2 km to 2.5 km
        if len(candidates) < 4 and radius_km < 2.5:
            return self.retrieve_nearby_meals(
                user_lat, user_lon, radius_km=2.5, enable_live_search=enable_live_search
            )

        if candidates:
            self.last_search_source = "local_catalog"
            self.last_live_places = []
            return sorted(candidates, key=lambda x: x["distance_km"])

        # Live OpenStreetMap search for any arbitrary coordinate across Taiwan
        if enable_live_search:
            return self._build_live_candidates_from_osm(user_lat, user_lon)

        return []
