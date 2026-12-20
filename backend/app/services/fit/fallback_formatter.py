"""F5-4: Deterministic Turkish fallback formatter for fit reports.

Produces empathetic, garment-focused explanations from Faz 4 engine codes
whenever the LLM is disabled, times out (>4s), returns invalid JSON, or
violates the ethical tone guard.
"""

from app.schemas.fit import FitExplanation
from app.services.fit.fit_engine import FitResult, RegionFitLabel

REGION_TR: dict[str, str] = {
    "chest": "Göğüs",
    "waist": "Bel",
    "hip": "Basen",
    "shoulder": "Omuz",
    "inseam": "İç bacak / paça",
}

LABEL_PHRASE_TR: dict[RegionFitLabel, str] = {
    "ideal": "kalıbıyla dengeli ve konforlu bir oturuş sunuyor",
    "relaxed": "hafif rahat bir bolluk payıyla hareket özgürlüğü sağlıyor",
    "loose": "dökümlü ve bol bir kesim hissi veriyor",
    "tight": "vücuda daha yakın ve dar bir kalıp profili gösteriyor",
}


def build_fallback_explanation(fit_result: FitResult) -> FitExplanation:
    why_it_fits: list[str] = []
    watch_outs: list[str] = []

    for region, label in fit_result.region_labels.items():
        region_name = REGION_TR.get(region, region.capitalize())
        phrase = LABEL_PHRASE_TR[label]
        if label in ("ideal", "relaxed"):
            why_it_fits.append(f"{region_name} hattında {phrase}.")
        elif label == "tight":
            watch_outs.append(
                f"{region_name} bölgesinde kesim dar kalabilir; "
                "daha rahat bir duruş için alternatif bedeni değerlendirebilirsiniz."
            )
        else:
            watch_outs.append(
                f"{region_name} hattında belirgin bir bolluk payı bulunuyor; "
                "daha dökümlü bir görünüm sunar."
            )

    if not why_it_fits:
        why_it_fits.append(
            f"Genel kalıp dengesi {fit_result.recommended_size} bedeninde "
            f"en uyumlu skoru ({fit_result.score}/100) veriyor."
        )

    for warning in fit_result.warnings:
        if warning.message_tr not in watch_outs:
            watch_outs.append(warning.message_tr)

    if fit_result.is_estimated_chart:
        watch_outs.append(
            "Ürün sayfasında tam ölçü tablosu yer almadığı için "
            "kategori standardı referans alınmıştır."
        )

    if fit_result.alternative_size:
        size_advice = (
            f"En dengeli uyum için {fit_result.recommended_size} bedenini öneriyoruz. "
            f"Farklı bir duruş tercih ederseniz {fit_result.alternative_size} bedeni de "
            "iyi bir alternatif olabilir."
        )
    else:
        size_advice = (
            f"Mevcut kalıp verilerine göre {fit_result.recommended_size} bedeni "
            "sizin için en konforlu ve dengeli seçeneği sunuyor."
        )

    return FitExplanation(
        why_it_fits=why_it_fits[:5],
        watch_outs=watch_outs[:5],
        size_advice=size_advice,
    )
