"""Layanan inferensi churn_model.pth (preprocessing identik dengan pipeline training) dan rekomendasi tindakan retensi."""
from pathlib import Path

import torch

MODEL_PATH = Path(__file__).resolve().parent.parent / "model" / "churn_model.pth"


class ChurnModel:
    def __init__(self, path: Path = MODEL_PATH) -> None:
        ckpt = torch.load(path, map_location="cpu", weights_only=True)
        self.num_cols: list[str] = ckpt["num_cols"]
        self.cat_cols: list[str] = ckpt["cat_cols"]
        self.mean: list[float] = ckpt["scaler_mean"]
        self.scale: list[float] = ckpt["scaler_scale"]
        self.categories: dict[str, list[str]] = ckpt["categories"]
        self.feature_names: list[str] = ckpt["feature_names"]
        self.metrics: dict = ckpt["metrics"]
        self.hyperparameters: dict = ckpt["hyperparameters"]
        self.linear = torch.nn.Linear(len(self.feature_names), 1)
        self.linear.load_state_dict(ckpt["state_dict"])
        self.linear.eval()

    def encode(self, row: dict) -> torch.Tensor:
        values: list[float] = []
        for col, m, s in zip(self.num_cols, self.mean, self.scale):
            values.append((float(row[col]) - m) / s)
        for col in self.cat_cols:
            cats = self.categories[col]
            value = str(row[col])
            if value not in cats:
                raise ValueError(f"Nilai '{value}' tidak valid untuk atribut {col}")
            values.extend(1.0 if value == c else 0.0 for c in cats[1:])
        return torch.tensor([values], dtype=torch.float32)

    def predict_proba(self, row: dict) -> float:
        with torch.no_grad():
            return float(torch.sigmoid(self.linear(self.encode(row))).item())

    def top_factors(self, row: dict, n: int = 3) -> list[dict]:
        """Kontribusi fitur linear (bobot x nilai ternormalisasi) untuk transparansi prediksi."""
        x = self.encode(row)[0]
        contrib = (self.linear.weight[0] * x).detach()
        order = torch.argsort(contrib.abs(), descending=True)[:n]
        return [
            {
                "feature": self.feature_names[i].split("__", 1)[-1],
                "contribution": round(float(contrib[i].item()), 4),
                "effect": "meningkatkan risiko" if contrib[i] > 0 else "menurunkan risiko",
            }
            for i in order.tolist()
        ]


def risk_category(probability: float) -> str:
    if probability < 0.35:
        return "Rendah"
    if probability < 0.65:
        return "Sedang"
    return "Tinggi"


def recommend_offer(row: dict, risk: str) -> str:
    """Aturan bisnis penawaran retensi berdasarkan profil kontrak, layanan, dan pembayaran."""
    if risk == "Rendah":
        return "Tidak perlu intervensi diskon; pertahankan komunikasi berkala."
    offers: list[str] = []
    if row.get("Contract") == "Month-to-month":
        offers.append("Konversi ke kontrak 1 tahun dengan diskon tagihan 15%")
    if row.get("InternetService") == "Fiber optic" and row.get("TechSupport") == "No":
        offers.append("Bundel Tech Support & Online Security gratis 3 bulan")
    if row.get("PaymentMethod") == "Electronic check":
        offers.append("Insentif kredit USD 10 untuk migrasi ke Auto-Debit")
    if not offers:
        offers.append("Panggilan evaluasi kualitas layanan & penyesuaian paket kuota")
    return " + ".join(offers[:2])
