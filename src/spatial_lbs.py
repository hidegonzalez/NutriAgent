"""
NutriAgent - Spatial LBS & Real-Time OpenStreetMap Restaurant Retrieval Engine
Module: src/spatial_lbs.py
Description: Performs geospatial indexing, Haversine distance calculations,
user-configurable search radius & transport mode ETA estimation (walking/ubike/scooter/driving),
real-time OpenStreetMap (Overpass API) nearby restaurant discovery across Taiwan,
and Google Maps deep-link generation for 1-tap navigation.
"""

import os
import math
import time
import json
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CATALOG_PATH = BASE_DIR / "data" / "meal_catalog.json"


class SpatialLBSEngine:
    """
    Location-Based Services (LBS) Engine for retrieving physical restaurants
    and convenience stores within user-selected distance and transport mode.
    """

    TRANSPORT_MODES: Dict[str, Dict[str, Any]] = {
        "walking": {"label": "步行", "icon": "🚶", "min_per_km": 12.0, "gmaps_mode": "walking"},
        "ubike": {"label": "騎車/YouBike", "icon": "🚲", "min_per_km": 4.0, "gmaps_mode": "bicycling"},
        "scooter": {"label": "機車", "icon": "🛵", "min_per_km": 2.0, "gmaps_mode": "driving"},
        "driving": {"label": "開車", "icon": "🚗", "min_per_km": 1.8, "gmaps_mode": "driving"},
    }

    PRESET_LOCATIONS = {
        "ntu_gongguan": {"name": "台大公館商圈 (NTU Gongguan)", "lat": 25.0135, "lon": 121.5342},
        "daan_park": {"name": "大安森林公園周邊 (Daan District)", "lat": 25.0268, "lon": 121.5358},
        "xinyi_center": {"name": "信義商圈 (Xinyi Commercial Center)", "lat": 25.0350, "lon": 121.5645}
    }

    OVERPASS_ENDPOINTS = [
        "https://overpass-api.de/api/interpreter",
    ]

    # Ordered with real restaurants/dining categories BEFORE convenience stores
    CHAIN_BRAND_RULES: List[Tuple[str, List[str], str]] = [
        ("POKE_", ["poke", "波奇", "夏威夷拌飯", "夏威夷"], "夏威夷拌飯"),
        ("FIT_", ["能量小姐", "健康餐", "水煮", "舒肥", "輕食", "沙拉", "給力盒子", "肌肉海灘", "享健康", "餐盒", "低卡"], "健康餐盒"),
        ("HOT_", ["涮涮鍋", "小火鍋", "石二鍋", "錢都", "鍋物", "火鍋", "築間", "肉多多", "hotpot"], "健康鍋物"),
        ("NOO_", ["越南", "河粉", "越式", "pho", "麵館", "麵食", "麵店", "牛肉麵", "陽春麵", "拉麵", "noodle"], "越式料理"),
        ("JPN_", ["大戶屋", "定食", "日本料理", "日式", "居酒屋", "勝博殿", "壽司", "彌生軒", "japanese"], "日式定食"),
        ("CAFE_", ["路易莎", "louisa", "星巴克", "starbucks", "cama", "咖啡", "早午餐", "brunch", "cafe"], "輕食咖啡館"),
        ("SUB_", ["subway", "賽百味", "潛艇堡", "三明治"], "美式輕食"),
        ("LSH_", ["梁社漢", "悟饕", "池上", "排骨", "便當", "雞肉飯", "燒臘", "自助餐"], "連鎖便當"),
        ("SUK_", ["sukiya", "すき家", "吉野家", "松屋", "丼飯"], "日式丼飯"),
        ("711_", ["7-eleven", "7-11", "統一超商", "seven-eleven", "seven eleven"], "便利商店"),
        ("FM_", ["familymart", "family mart", "全家"], "便利商店"),
    ]

    FALLBACK_STORE_META: Dict[str, Dict[str, Any]] = {
        "FIT_": {"label_tpl": "健康輕食餐盒 ({area}周邊)", "maps_kw": "健康餐盒", "dist_km": 0.50},
        "POKE_": {"label_tpl": "夏威夷波奇拌飯 ({area}周邊)", "maps_kw": "夏威夷拌飯 Poke", "dist_km": 0.55},
        "HOT_": {"label_tpl": "日式昆布個人涮涮鍋 ({area}周邊)", "maps_kw": "涮涮鍋", "dist_km": 0.60},
        "NOO_": {"label_tpl": "越式清燉河粉料理 ({area}周邊)", "maps_kw": "越南河粉", "dist_km": 0.55},
        "JPN_": {"label_tpl": "日式定食專賣 ({area}周邊)", "maps_kw": "日式定食", "dist_km": 0.65},
        "CAFE_": {"label_tpl": "輕食咖啡館 ({area}周邊)", "maps_kw": "路易莎咖啡 輕食", "dist_km": 0.50},
        "LSH_": {"label_tpl": "連鎖台式便當 ({area}周邊)", "maps_kw": "梁社漢排骨 便當", "dist_km": 0.60},
        "SUB_": {"label_tpl": "Subway 潛艇堡 ({area}周邊)", "maps_kw": "Subway 潛艇堡", "dist_km": 0.70},
        "711_": {"label_tpl": "7-Eleven ({area}鄰近門市)", "maps_kw": "7-Eleven", "dist_km": 0.45},
        "FM_": {"label_tpl": "全家便利商店 ({area}鄰近門市)", "maps_kw": "全家便利商店", "dist_km": 0.48},
    }

    def __init__(self, catalog_path: Optional[str] = None):
        target_path = Path(catalog_path) if catalog_path else DEFAULT_CATALOG_PATH
        with open(target_path, "r", encoding="utf-8") as f:
            self.catalog = json.load(f)
        self.last_search_source = "local_catalog"
        self.last_live_places: List[Dict[str, Any]] = []
        self._places_cache: Dict[str, Tuple[float, List[Dict[str, Any]]]] = {}
        self._places_cache_ttl_sec = 1800.0  # 30-min spatial grid cache to conserve API quota

    @classmethod
    def get_transport_meta(cls, transport_mode: str) -> Dict[str, Any]:
        return cls.TRANSPORT_MODES.get(str(transport_mode or "walking").lower(), cls.TRANSPORT_MODES["walking"])

    @classmethod
    def estimate_travel_minutes(cls, dist_km: float, transport_mode: str = "walking") -> int:
        meta = cls.get_transport_meta(transport_mode)
        return max(1, int(round(dist_km * meta["min_per_km"])))

    @classmethod
    def build_maps_links(
        cls,
        meal_dict: Dict[str, Any],
        transport_mode: str = "walking",
        area_name: str = "",
        maps_keyword: str = ""
    ) -> Dict[str, str]:
        """
        Build mobile-friendly Google Maps deep links:
        - Exact coordinates (local_catalog / osm_live): direct turn-by-turn directions (`maps/dir`)
          plus place search URL (`maps/search`).
        - Area nearby fallback (chain_standard_nearby): Google Maps nearby store search
          (`maps/search/?api=1&query=<area>+<keyword>`) so users see real stores with ratings & navigate.
        """
        meta = cls.get_transport_meta(transport_mode)
        gmaps_mode = meta.get("gmaps_mode", "walking")
        lbs_source = meal_dict.get("lbs_source", "local_catalog")
        coords = meal_dict.get("coordinates") or {}
        lat = coords.get("lat")
        lon = coords.get("lon")
        store_name = str(meal_dict.get("store_name", "")).strip()

        if lbs_source == "google_places_live" and meal_dict.get("google_maps_uri"):
            uri = str(meal_dict["google_maps_uri"])
            return {
                "maps_url": uri,
                "maps_search_url": uri,
                "maps_label": "直接開啟該店家 Google 地圖",
            }

        if lbs_source == "chain_standard_nearby":
            kw = maps_keyword or meal_dict.get("store_category") or store_name
            query_str = f"{area_name} {kw}".strip() if area_name and area_name != "您所在商圈" else kw
            search_url = f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(query_str)}"
            return {
                "maps_url": search_url,
                "maps_search_url": search_url,
                "maps_label": "在 Google 地圖找附近店家",
            }

        if lat is not None and lon is not None:
            dir_url = (
                f"https://www.google.com/maps/dir/?api=1"
                f"&destination={lat},{lon}&travelmode={gmaps_mode}"
            )
            search_q = store_name or f"{lat},{lon}"
            search_url = f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(search_q)}"
            return {
                "maps_url": dir_url,
                "maps_search_url": search_url,
                "maps_label": "開啟 Google 地圖導航",
            }

        fallback_url = f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(store_name or '健康餐盒')}"
        return {
            "maps_url": fallback_url,
            "maps_search_url": fallback_url,
            "maps_label": "開啟 Google 地圖",
        }

    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate great-circle distance between two GPS coordinates in kilometers."""
        R = 6371.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = math.sin(delta_phi / 2.0) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return round(R * c, 3)

    INAPPROPRIATE_STORE_KEYWORDS: List[str] = [
        "肉包", "包子", "饅頭", "豆漿", "永和", "燒餅", "油條",
        "炸雞", "鹹酥雞", "鹽酥雞", "雞排", "飲料", "手搖", "茶飲", "珍奶",
        "冰店", "甜品", "蛋糕", "麵包", "烘焙", "水餃", "鍋貼", "臭豆腐",
        "滷味", "串燒", "酒吧", "宵夜", "夜市", "麥當勞", "肯德基", "漢堡王",
        "披薩", "pizza", "必勝客", "達美樂", "mcdonald", "kfc", "burger king"
    ]

    GOOGLE_CATEGORY_QUERIES: List[Tuple[str, str]] = [
        ("FIT_", "健康餐盒 舒肥 水煮餐"),
        ("HOT_", "涮涮鍋 個人小火鍋"),
        ("NOO_", "越南河粉 越式料理"),
        ("POKE_", "夏威夷拌飯 Poke 輕食沙拉"),
    ]

    def _query_google_places_text(
        self,
        api_key: str,
        prefix: str,
        text_query: str,
        user_lat: float,
        user_lon: float,
        radius_m: int,
        transport_mode: str
    ) -> List[Dict[str, Any]]:
        """Run a single Google Places API (New) Text Search for a specific dining category."""
        url = "https://places.googleapis.com/v1/places:searchText"
        payload = {
            "textQuery": text_query,
            "languageCode": "zh-TW",
            "maxResultCount": 5,
            "locationBias": {
                "circle": {
                    "center": {"latitude": float(user_lat), "longitude": float(user_lon)},
                    "radius": float(radius_m),
                }
            },
        }
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "X-Goog-Api-Key": api_key,
                    "X-Goog-FieldMask": (
                        "places.displayName,places.location,places.googleMapsUri,"
                        "places.primaryType,places.types"
                    ),
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=6.0) as resp:
                parsed = json.loads(resp.read().decode("utf-8"))

            max_km = max(radius_m / 1000.0, 2.5)
            results: List[Dict[str, Any]] = []
            for p in parsed.get("places", []):
                name = (p.get("displayName") or {}).get("text", "").strip()
                loc = p.get("location") or {}
                lat = loc.get("latitude")
                lon = loc.get("longitude")
                if not name or lat is None or lon is None:
                    continue
                name_l = name.lower()
                if any(bad in name_l for bad in self.INAPPROPRIATE_STORE_KEYWORDS):
                    continue
                dist = self.haversine_distance(user_lat, user_lon, float(lat), float(lon))
                if dist > max_km:
                    continue
                primary_type = str(p.get("primaryType") or "").lower()
                types_list = [str(t).lower() for t in (p.get("types") or [])]
                results.append({
                    "name": name,
                    "brand": "",
                    "shop": "",
                    "amenity": "restaurant",
                    "cuisine": " ".join([primary_type] + types_list),
                    "primary_type": primary_type,
                    "forced_prefix": prefix,
                    "google_maps_uri": p.get("googleMapsUri", ""),
                    "lat": float(lat),
                    "lon": float(lon),
                    "distance_km": dist,
                    "walking_time_min": self.estimate_travel_minutes(dist, "walking"),
                    "travel_time_min": self.estimate_travel_minutes(dist, transport_mode),
                    "source": "google_places_live",
                })
            return sorted(results, key=lambda x: x["distance_km"])
        except Exception:
            return []

    def _query_google_places(
        self,
        user_lat: float,
        user_lon: float,
        radius_m: int = 1200,
        transport_mode: str = "walking"
    ) -> List[Dict[str, Any]]:
        """
        Query Google Maps Places API (New) `searchText` across verified healthy dining categories
        in parallel when GOOGLE_MAPS_API_KEY is set, ensuring every returned store genuinely sells
        that category (e.g., real 健康餐盒, 涮涮鍋, 越式河粉, 波奇拌飯) instead of random nearby shops.
        Uses 30-minute spatial grid cache to conserve API quota.
        """
        api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
        if not api_key:
            return []

        clamped_m = max(500, min(int(radius_m), 10000))
        cache_key = f"txt_{round(user_lat, 3)}_{round(user_lon, 3)}_{round(clamped_m / 500)}"
        now = time.time()
        cached = self._places_cache.get(cache_key)
        if cached and (now - cached[0]) < self._places_cache_ttl_sec:
            return cached[1]

        places: List[Dict[str, Any]] = []
        seen_names: set = set()
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [
                pool.submit(
                    self._query_google_places_text,
                    api_key, prefix, q, user_lat, user_lon, clamped_m, transport_mode
                )
                for prefix, q in self.GOOGLE_CATEGORY_QUERIES
            ]
            for fut in futures:
                for item in fut.result():
                    if item["name"] not in seen_names:
                        seen_names.add(item["name"])
                        places.append(item)

        places.sort(key=lambda x: x["distance_km"])
        if places:
            self._places_cache[cache_key] = (now, places)
        return places

    def _match_google_place_prefix(self, place: Dict[str, Any]) -> Optional[str]:
        """Strictly map a real Google Places store to a matching clinical nutrition template prefix."""
        name_l = str(place.get("name", "")).lower()
        if any(bad in name_l for bad in self.INAPPROPRIATE_STORE_KEYWORDS):
            return None

        # If fetched via targeted category Text Search, trust the category tag after blacklist check
        if place.get("forced_prefix"):
            return str(place["forced_prefix"])

        # 1. Exact keyword/brand rule match
        prefix = self._match_brand_prefix(place)
        if prefix:
            return prefix

        # 2. Strict cuisine type match (never blindly map generic 'restaurant' or 'breakfast_restaurant'!)
        cuisine = str(place.get("cuisine", "")).lower()
        if any(t in cuisine for t in ["hot_pot", "shabu"]) or "鍋" in name_l:
            return "HOT_"
        if any(t in cuisine for t in ["vietnamese"]) or any(k in name_l for k in ["河粉", "越式", "越南"]):
            return "NOO_"
        if any(k in name_l for k in ["健康餐", "舒肥", "水煮", "低卡", "餐盒", "能量", "給力", "野餐", "輕島"]):
            return "FIT_"
        if any(k in name_l for k in ["波奇", "poke", "夏威夷拌飯"]):
            return "POKE_"
        if any(k in name_l for k in ["大戶屋", "彌生軒", "勝博殿", "定食"]):
            return "JPN_"
        if any(k in name_l for k in ["路易莎", "星巴克", "starbucks", "louisa", "早午餐", "brunch", "溫沙拉"]):
            return "CAFE_"
        return None

    def _query_overpass_stores(
        self,
        user_lat: float,
        user_lon: float,
        radius_m: int = 1200,
        transport_mode: str = "walking"
    ) -> List[Dict[str, Any]]:
        """Query OpenStreetMap Overpass API for real restaurants, cafes, and stores within radius_m."""
        clamped_m = max(300, min(int(radius_m), 10000))
        query = f"""
        [out:json][timeout:4];
        (
          node["amenity"~"restaurant|fast_food|cafe"](around:{clamped_m},{user_lat},{user_lon});
          node["shop"="convenience"](around:{clamped_m},{user_lat},{user_lon});
        );
        out 60;
        """
        data = urllib.parse.urlencode({"data": query}).encode("utf-8")

        for ep in self.OVERPASS_ENDPOINTS:
            try:
                req = urllib.request.Request(
                    ep,
                    data=data,
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "User-Agent": "NutriAgent/2.4 (IoT Dietary Decision Agent)"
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
                            "walking_time_min": self.estimate_travel_minutes(dist, "walking"),
                            "travel_time_min": self.estimate_travel_minutes(dist, transport_mode),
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
                headers={"User-Agent": "NutriAgent/2.4", "Accept-Language": "zh-TW"}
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
        haystack = " ".join([
            place.get("name", ""),
            place.get("brand", ""),
            place.get("cuisine", "")
        ]).lower()
        for prefix, keywords, _ in self.CHAIN_BRAND_RULES:
            if any(kw in haystack for kw in keywords):
                return prefix
        if place.get("amenity") == "cafe":
            return "CAFE_"
        if place.get("shop") == "convenience":
            return "711_"
        return None

    def _decorate_transport(
        self,
        meal_dict: Dict[str, Any],
        dist_km: float,
        transport_mode: str,
        area_name: str = "",
        maps_keyword: str = ""
    ) -> Dict[str, Any]:
        meta = self.get_transport_meta(transport_mode)
        meal_dict["distance_km"] = dist_km
        meal_dict["walking_time_min"] = self.estimate_travel_minutes(dist_km, "walking")
        meal_dict["travel_time_min"] = self.estimate_travel_minutes(dist_km, transport_mode)
        meal_dict["transport_mode"] = transport_mode
        meal_dict["transport_label"] = meta["label"]
        meal_dict["transport_icon"] = meta["icon"]
        links = self.build_maps_links(
            meal_dict,
            transport_mode=transport_mode,
            area_name=area_name,
            maps_keyword=maps_keyword
        )
        meal_dict.update(links)
        return meal_dict

    def _build_live_candidates_from_osm(
        self,
        user_lat: float,
        user_lon: float,
        radius_km: float = 1.2,
        transport_mode: str = "walking"
    ) -> List[Dict[str, Any]]:
        """
        Search real nearby restaurants & stores within user-selected radius_km:
        1. Primary: Google Maps Places API (New) when GOOGLE_MAPS_API_KEY is set -> exact real store names,
           exact GPS distances, and direct 1-tap `googleMapsUri` store links.
        2. Fallback: OpenStreetMap Overpass API + Nominatim area search.
        """
        radius_m = int(max(0.5, min(radius_km, 10.0)) * 1000)

        # Priority 1: Google Maps Places API (New)
        places = self._query_google_places(user_lat, user_lon, radius_m=radius_m, transport_mode=transport_mode)
        used_google_places = bool(places)
        if used_google_places and len(places) < 6 and radius_m < 2500:
            wider = self._query_google_places(user_lat, user_lon, radius_m=2500, transport_mode=transport_mode)
            if len(wider) > len(places):
                places = wider

        # Priority 2: OpenStreetMap Overpass fallback if Google Places key not set or returned empty
        if not places:
            places = self._query_overpass_stores(user_lat, user_lon, radius_m=radius_m, transport_mode=transport_mode)
            if len(places) < 6 and radius_m < 2500:
                places = self._query_overpass_stores(user_lat, user_lon, radius_m=2500, transport_mode=transport_mode)

        self.last_live_places = places[:15]
        matched_brands: Dict[str, List[Dict[str, Any]]] = {}
        max_stores_per_prefix = 4

        for place in places:
            prefix = self._match_google_place_prefix(place) if used_google_places else self._match_brand_prefix(place)
            if not prefix:
                continue
            bucket = matched_brands.setdefault(prefix, [])
            if len(bucket) < max_stores_per_prefix and all(p["name"] != place["name"] for p in bucket):
                bucket.append(place)

        dynamic_candidates: List[Dict[str, Any]] = []
        if matched_brands:
            self.last_search_source = "google_places_live" if used_google_places else "osm_live_overpass"
            for prefix, store_list in matched_brands.items():
                templates = [m for m in self.catalog if m["meal_id"].startswith(prefix)]
                for s_idx, store in enumerate(store_list):
                    for tpl in templates:
                        m_copy = tpl.copy()
                        if s_idx > 0:
                            m_copy["meal_id"] = f"{tpl['meal_id']}__s{s_idx}"
                        m_copy["store_name"] = store["name"]
                        m_copy["coordinates"] = {"lat": store["lat"], "lon": store["lon"]}
                        m_copy["lbs_source"] = "google_places_live" if used_google_places else "osm_live"
                        if store.get("google_maps_uri"):
                            m_copy["google_maps_uri"] = store["google_maps_uri"]
                        self._decorate_transport(m_copy, store["distance_km"], transport_mode)
                        dynamic_candidates.append(m_copy)

        # Ensure rich non-convenience restaurant diversity if live search returned fewer than 3 real non-convenience stores
        non_conv_matched = [p for p in matched_brands if p not in ("711_", "FM_")]
        min_real_non_conv = 3 if used_google_places else 4
        if len(non_conv_matched) < min_real_non_conv:
            area_name = self._reverse_geocode_area(user_lat, user_lon)
            if not matched_brands:
                self.last_search_source = "chain_standard_fallback"
            fallback_order = ["FIT_", "POKE_", "HOT_", "NOO_", "JPN_", "CAFE_", "LSH_", "SUB_", "711_", "FM_"]
            for prefix in fallback_order:
                if prefix in matched_brands:
                    continue
                meta = self.FALLBACK_STORE_META[prefix]
                templates = [m for m in self.catalog if m["meal_id"].startswith(prefix)]
                est_dist = min(radius_km, meta["dist_km"])
                for tpl in templates:
                    m_copy = tpl.copy()
                    m_copy["store_name"] = meta["label_tpl"].format(area=area_name)
                    m_copy["coordinates"] = {"lat": user_lat, "lon": user_lon}
                    m_copy["lbs_source"] = "chain_standard_nearby"
                    self._decorate_transport(
                        m_copy,
                        round(est_dist, 3),
                        transport_mode,
                        area_name=area_name,
                        maps_keyword=meta["maps_kw"]
                    )
                    dynamic_candidates.append(m_copy)

        return sorted(dynamic_candidates, key=lambda x: x["distance_km"])

    def retrieve_nearby_meals(
        self,
        user_lat: float,
        user_lon: float,
        radius_km: float = 1.2,
        enable_live_search: bool = False,
        transport_mode: str = "walking"
    ) -> List[Dict[str, Any]]:
        """
        Retrieve all available meals within user-configured radius_km, augmenting each
        candidate with Haversine distance, transport-mode ETA, and Google Maps link.
        """
        candidates = []
        for meal in self.catalog:
            coords = meal.get("coordinates", {})
            m_lat = coords.get("lat", user_lat)
            m_lon = coords.get("lon", user_lon)

            dist = self.haversine_distance(user_lat, user_lon, m_lat, m_lon)
            if dist <= radius_km:
                m_copy = meal.copy()
                m_copy["lbs_source"] = "local_catalog"
                self._decorate_transport(m_copy, dist, transport_mode)
                candidates.append(m_copy)

        # Graceful degradation (Algorithm 1 Line 09): expand radius once from <=1.2 km to 2.5 km when < 4 items
        if len(candidates) < 4 and radius_km < 2.5 and not enable_live_search:
            return self.retrieve_nearby_meals(
                user_lat, user_lon, radius_km=2.5, enable_live_search=False, transport_mode=transport_mode
            )

        if candidates:
            self.last_search_source = "local_catalog"
            self.last_live_places = []
            return sorted(candidates, key=lambda x: x["distance_km"])

        if enable_live_search:
            return self._build_live_candidates_from_osm(
                user_lat, user_lon, radius_km=radius_km, transport_mode=transport_mode
            )

        return []
