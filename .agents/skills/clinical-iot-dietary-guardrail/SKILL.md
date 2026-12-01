---
name: clinical-iot-dietary-guardrail
description: >-
  Architecting deterministic Medical Nutrition Therapy (MNT) hard-constraint gates,
  Taiwan FDA (TFDA) 11-category food allergen alias isolation, cross-sensor wearable IoT
  plausibility checks (filtering vehicle vibration artifacts), and damped dynamic TDEE
  calculation with single-meal physiological caps. Use this skill when building healthcare,
  clinical nutrition, wearable fitness, or safety-critical dietary recommendation agents
  requiring 0.0% Clinical and Allergen Violation Rates (CVR/AVR = 0%).
---

# 臨床營養硬約束閘門與穿戴式 IoT 代謝管線架構 (Clinical MNT Gate & Wearable IoT Metabolic Pipeline)

本技能提煉自 **NutriAgent (v2.0)** 專題，提供一套將「穿戴式 IoT 生理感測誤差校正」與「確定性醫學營養治療 (MNT) 零容忍防禦閘門」解耦並前置於所有 AI/LLM 模型之前的標準工程範式，確保 **臨床禁忌違規率 (CVR = 0.0%)** 與 **過敏原違規率 (AVR = 0.0%)**。

---

## 🛡️ 1. 核心設計原則：安全與偏好解耦 (Safety-Preference Decoupling)

在醫療與健康飲食決策中，**安全邊界不可交易（Safety constraints are non-negotiable）**：
1. **禁止將臨床禁忌當成軟性獎勵懲罰**：不可依賴神經網路或 LLM Prompt 自行權衡「口味 vs. 鈉含量」。所有候選項目必須先通過確定性布林閘門 (`ClinicalRulesEngine`) 篩選出 `SafePool`，AI 模型僅能對 `SafePool` 內的合規餐點進行排序與解釋。
2. **安全池為空時絕不放寬規則 (`Never-Relax Invariant`)**：當周邊 `SafePool` 為空時，系統不得退回次要危險選項（如僅排除過敏原但放行高鈉餐點），必須回傳 `NO_COMPLIANT_MEAL` 並附上定製化減害點餐建議 (`order_tips`)。

---

## 🧬 2. 衛福部 TFDA 11 類強制過敏原別名展開與臨床硬閘門

以下為對齊台灣衛福部食藥署（TFDA）11 項強制標示過敏原，並結合 **2025 AHA/ACC 高血壓指引**、**ADA 2026 糖尿病照護標準**、**2020 ACR 痛風指引** 與 **CKD 慢性腎臟病限鉀磷規則** 的標準實作模板：

```python
from typing import Dict, Any, Tuple, List, Set

class ClinicalRulesEngine:
    """確定性臨床與過敏原硬約束閘門 (CVR = 0.0%, AVR = 0.0%)"""

    ALLERGEN_ALIAS_MAP: Dict[str, Set[str]] = {
        "crustacean": {"crustacean", "shellfish", "shrimp", "crab", "lobster", "seafood", "甲殼類", "蝦", "蟹"},
        "mango": {"mango", "芒果"},
        "peanuts": {"peanuts", "peanut", "花生"},
        "dairy": {"dairy", "milk", "goat_milk", "cheese", "butter", "lactose", "奶製品", "牛奶", "羊奶", "乳糖"},
        "egg": {"egg", "eggs", "蛋類", "雞蛋", "鴨蛋"},
        "tree_nuts": {"tree_nuts", "nuts", "almond", "walnut", "cashew", "堅果", "堅果類", "杏仁", "核桃", "腰果"},
        "sesame": {"sesame", "芝麻"},
        "gluten": {"gluten", "wheat", "barley", "rye", "oats", "麩質", "小麥", "大麥", "燕麥"},
        "soy": {"soy", "soybean", "tofu", "edamame", "大豆", "黃豆", "毛豆"},
        "fish": {"fish", "salmon", "tilapia", "milkfish", "seafood", "魚類", "魚", "鯛魚", "虱目魚", "鮭魚"},
        "sulfites": {"sulfites", "sulfur_dioxide", "so2", "亞硫酸鹽", "二氧化硫"},
        "seafood": {"seafood", "fish", "shellfish", "crustacean", "shrimp", "crab", "squid", "clam", "海鮮", "魚貝"}
    }

    def check_allergen_conflict(self, meal_allergens: List[str], user_allergens: List[str]) -> Tuple[bool, List[str]]:
        if not user_allergens or not meal_allergens:
            return False, []
        meal_set = {str(a).lower().strip() for a in meal_allergens}
        conflicts = []
        for u_all in user_allergens:
            u_clean = str(u_all).lower().strip()
            aliases = self.ALLERGEN_ALIAS_MAP.get(u_clean, {u_clean})
            if meal_set.intersection(aliases):
                conflicts.append(u_clean)
        return len(conflicts) > 0, conflicts

    def evaluate_meal_safety(self, meal: Dict[str, Any], health_profile: Dict[str, Any]) -> Tuple[bool, List[str]]:
        violations = []
        metrics = health_profile.get("metrics", {})
        has_allergy, conflicts = self.check_allergen_conflict(meal.get("allergens", []), health_profile.get("allergens", []))
        if has_allergy:
            violations.append(f"違反 TFDA 過敏安全紅線: 含 [{', '.join(conflicts)}]")

        # 1. 高血壓 (2025 AHA/ACC: SBP >= 130 or DBP >= 85 -> 單餐鈉 <= 700mg 且禁深層油炸)
        if metrics.get("blood_pressure_systolic", 115) >= 130 or metrics.get("blood_pressure_diastolic", 75) >= 85:
            if meal.get("sodium_mg", 0) > 700 or meal.get("is_deep_fried", False):
                violations.append("違反高血壓得舒限鈉與非油炸標準")

        # 2. 糖尿病前期 (ADA 2026: 空腹血糖 >= 100 -> 禁高 GI 且添加糖 <= 5g)
        if metrics.get("fasting_glucose_mg_dl", 90) >= 100:
            if meal.get("glycemic_index") == "High" or meal.get("added_sugar_g", 0) > 5.0:
                violations.append("違反糖尿病前期控糖標準")

        # 3. 高尿酸與痛風 (2020 ACR: 尿酸 >= 7.0 -> 禁高普林)
        if metrics.get("uric_acid_mg_dl", 5.0) >= 7.0 and meal.get("purine_level") == "High":
            violations.append("違反痛風低普林標準")

        # 4. 高血脂 (LDL-C >= 130 -> 飽和脂肪 <= 5g 且非油炸)
        if metrics.get("ldl_c_mg_dl", 100) >= 130 and (meal.get("saturated_fat_g", 0) > 5.0 or meal.get("is_deep_fried", False)):
            violations.append("違反降血脂飽和脂肪標準")

        # 5. 慢性腎臟病 (CKD Stage 3+: eGFR < 60 -> 禁高鉀/高磷)
        if metrics.get("egfr_ml_min", 95.0) < 60.0:
            if meal.get("potassium_level") == "High" or meal.get("phosphorus_level") == "High":
                violations.append("違反慢性腎臟病限鉀限磷標準")

        return len(violations) == 0, violations
```

---

## ⌚ 3. 穿戴式 IoT 跨感測器合理性檢查與阻尼動態 TDEE

消費級穿戴手錶（Android Health Connect / Apple HealthKit）之活動能量消耗誤差普遍超過 30%，且手機置於車架震動常產生假步數。必須實作三道防線：

1. **跨感測器合理性檢查 (`plausibility_check`)**：當步數激增（如 $> 10,000$ 步）但平均心率仍處於靜止區間（$\le 70\text{ bpm}$）時，判定為交通工具震動偽訊號（Transportation Artifact），自動下修有效步數與活動熱量並標記 `low_confidence = True`。
2. **活動熱量安全阻尼係數 ($\alpha = 0.65$)**：
   $$\text{Dynamic TDEE} = \text{BMR}_{\text{Mifflin-St Jeor}} + 0.65 \times C_{\text{active}}$$
3. **單餐生理吸收上限 ($\text{Cap} = 900\text{ kcal}$)**：
   $$\text{Budget}_{\text{meal}} = \min(\text{Dynamic TDEE} \times \text{Ratio}_t, \, 900.0)$$
   避免高強度運動後將上千大卡全數塞入單一餐次，導致演算法被迫推薦高熱量油炸垃圾食物。

