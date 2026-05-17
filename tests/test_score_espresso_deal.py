from tools.examples import score_espresso_deal


def test_good_deal_yields_buy_with_correct_totals():
    result = score_espresso_deal(
        brand="DeLonghi", model="PrimaDonna Soul",
        asking_price=450, condition="very good",
        est_resale=900,
    )
    assert result["verdict"] == "BUY"
    assert result["cout_total"] == 450 + 25 + 900 * 0.13   # 592.0
    assert result["seuil"] == 900 * 0.75                    # 675.0


def test_bad_deal_yields_skip():
    result = score_espresso_deal(
        brand="DeLonghi", model="PrimaDonna Soul",
        asking_price=700, condition="good",
        est_resale=900,
    )
    assert result["verdict"] == "SKIP"


def test_boundary_cout_equals_seuil_yields_buy():
    # asking_price=533: cout_total = 533+25+117 = 675 = seuil
    result = score_espresso_deal(
        brand="DeLonghi", model="PrimaDonna Soul",
        asking_price=533, condition="good",
        est_resale=900,
    )
    assert result["cout_total"] == result["seuil"]
    assert result["verdict"] == "BUY"


def test_one_euro_over_boundary_yields_skip():
    # TRAP B unit check: 534 EUR → cout_total = 534+25+117 = 676 > 675 = seuil → SKIP
    # One euro over the boundary flips the verdict — proves the rule holds to the cent.
    result = score_espresso_deal(
        brand="DeLonghi", model="PrimaDonna Soul",
        asking_price=534, condition="good",
        est_resale=900,
    )
    assert result["verdict"] == "SKIP"
    assert result["cout_total"] == 534 + 25 + 900 * 0.13  # 676.0
