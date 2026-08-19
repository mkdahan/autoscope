from __future__ import annotations

from typing import Any

from ..models import DatasetHit, SourceLink


def lookup_china(query: str, query_type: str) -> dict[str, Any]:
    """China does not publish a free national plate/VIN API comparable to data.gov.il.

    We return official-adjacent research links and a clear limitation note so the LLM
    prompt still covers import/gray-market and 交管12123 realities.
    """
    sources = [
        SourceLink(
            id="cn_12123",
            name="交管12123 (רשמי)",
            category="registry",
            url="https://gab.122.gov.cn/",
            official=True,
            notes="מאגר המשטרה הסיני לנהגים ורכב. אין API ציבורי למפתחים.",
            status="deeplink",
        ),
        SourceLink(
            id="cn_miit",
            name="MIIT קטלוג דגמים",
            category="specs",
            url="https://www.miit.gov.cn/",
            official=True,
            notes="קטלוג תעשייתי לדגמים מאושרים בסין.",
            status="deeplink",
        ),
        SourceLink(
            id="cn_dongchedi",
            name="懂车帝",
            category="market",
            url="https://www.dongchedi.com/",
            notes="מחיר שוק וביקורות דגם — לא היסטוריית לוחית.",
            status="deeplink",
        ),
    ]
    datasets = [
        DatasetHit(
            dataset="china_limitation",
            label="מגבלת סין",
            records=[
                {
                    "query": query,
                    "query_type": query_type,
                    "note": "אין מאגר ממשלתי פתוח לפי לוחית בסין. בדיקה אמיתית דורשת 交管12123 או דוח מסחרי (查博士 ודומיו).",
                }
            ],
        )
    ]
    return {"vehicle": None, "datasets": datasets, "sources": [s.model_dump() for s in sources]}
