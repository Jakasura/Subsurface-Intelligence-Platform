import pandas as pd

def generate_survey(df_sections):

    rows=[]

    md=0
    inc=0
    azi=0

    step=30

    for _,r in df_sections.iterrows():

        length=r["Length"]

        n=int(length/step)

        for i in range(n):

            md += step

            if r["Type"]=="Build":

                inc=min(
                    r["Target_INC"],
                    inc+r["DLS"]
                )

            elif r["Type"]=="Drop":

                inc=max(
                    r["Target_INC"],
                    inc-r["DLS"]
                )

            azi=r["Azimuth"]

            rows.append({

                "MD":md,
                "INC":inc,
                "AZI":azi

            })

    return pd.DataFrame(rows)