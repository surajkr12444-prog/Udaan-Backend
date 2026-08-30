SCHEMES = [
    {"id":"pmegp","type":"Subsidy","categories":["general","woman","sc_st","obc","minority","disability"],"stages":["idea","new"],"sectors":["manufacturing","services","food","handicraft"],"locations":["rural","urban","semi_urban"],"min":1,"max":25},
    {"id":"mudra","type":"Loan","categories":["general","woman","sc_st","obc","minority","disability"],"stages":["idea","new","existing"],"sectors":["manufacturing","trading","services","food","handicraft","vending"],"locations":["rural","urban","semi_urban"],"min":0,"max":20},
    {"id":"standup","type":"Loan","categories":["woman","sc_st"],"stages":["idea","new"],"sectors":["manufacturing","trading","services","agriculture"],"locations":["rural","urban","semi_urban"],"min":10,"max":100},
    {"id":"seedfund","type":"Grant","categories":["general","woman","sc_st","obc","minority","disability"],"stages":["idea","new"],"sectors":["technology","services","manufacturing"],"locations":["urban","semi_urban"],"min":0,"max":50},
    {"id":"scsthub","type":"Support","categories":["sc_st"],"stages":["new","existing","established"],"sectors":["manufacturing","trading","services"],"locations":["rural","urban","semi_urban"],"min":0,"max":30},
    {"id":"nmdfc","type":"Loan","categories":["minority"],"stages":["idea","new","existing"],"sectors":["manufacturing","trading","services","handicraft","food"],"locations":["rural","urban","semi_urban"],"min":.5,"max":20},
    {"id":"nhfdc","type":"Loan","categories":["disability"],"stages":["idea","new","existing"],"sectors":["manufacturing","trading","services","handicraft"],"locations":["rural","urban","semi_urban"],"min":.25,"max":25},
    {"id":"udyogini","type":"Subsidy","categories":["woman"],"stages":["idea","new"],"sectors":["trading","food","handicraft","services"],"locations":["rural","semi_urban"],"min":.1,"max":3},
]

def rank_schemes(profile: dict) -> list[tuple[str,int,str]]:
    ranked = []
    for s in SCHEMES:
        score = 48
        if profile.get("business_sector") in s["sectors"]: score += 16
        if profile.get("business_stage") in s["stages"]: score += 11
        if profile.get("business_location") in s["locations"]: score += 9
        if profile.get("category") in s["categories"]: score += 8
        fmin, fmax = profile.get("funding_min"), profile.get("funding_max")
        if fmin is not None and fmax is not None and s["max"] >= fmin and s["min"] <= fmax: score += 8
        ranked.append((s["id"], min(score,98), s["type"]))
    return sorted(ranked, key=lambda x: x[1], reverse=True)
