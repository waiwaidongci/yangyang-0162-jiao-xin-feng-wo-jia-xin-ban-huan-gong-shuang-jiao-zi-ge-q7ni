from datetime import date


def seed(conn):
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO adhesive_lots VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
            [("GLUE-RIV", "河岸胶业", "入厂批书-316"), ("GLUE-BLD", "北岬工业胶", "入厂批书-918")],
        )
        cur.executemany(
            "INSERT INTO permitted_faces VALUES (%s,'kraft',%s,%s,%s) ON CONFLICT DO NOTHING",
            [("GLUE-RIV", "top", date(2027, 5, 20), "上面小试-83"),
             ("GLUE-BLD", "bottom", date(2027, 4, 30), "下层剥离见证-17")],
        )
        trial_values = []
        for i in range(21):
            top, bottom = 50 + 6 * (i % 7), 55 + 10 * (i // 7)
            perturbation = .12 * (i % 3 - 1)
            trial_values.append((f"PEEL-{i:02}", top, bottom, 11 + .40 * top + .08 * bottom + perturbation,
                                 9 + .10 * top + .33 * bottom - perturbation, f"剥离纸本-{i:02}"))
        cur.executemany(
            """
            INSERT INTO peel_trials(code,substrate,top_gsm,bottom_gsm,top_peel_n,bottom_peel_n,evidence_ref)
            VALUES (%s,'kraft',%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING
            """, trial_values,
        )
        conn.execute(
            """
            INSERT INTO bonding_recipes(code,substrate,top_lot,bottom_lot,top_gsm,bottom_gsm,min_peel_n)
            VALUES ('BOND-23','kraft','GLUE-RIV','GLUE-BLD',70,66,35) ON CONFLICT DO NOTHING
            """
        )
