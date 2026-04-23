import streamlit as st
import pandas as pd

def help_petrophysics():

    st.subheader("Petrophysical Calculations")

    calc_type = st.selectbox(
        "Calculation Type:",
        [
            "Volume Shale (Vsh)",
            "Porosity",
            "Water Saturation (Sw)",
            "Permeability",
            "Qv Correlations",
            "Other Calculations",
        ],
    )

    st.divider()

    # ======================================================
    # VOLUME SHALE (Vsh)
    # ======================================================
    if calc_type == "Volume Shale (Vsh)":

        # ---------------------------
        # Tabel Perbandingan Metode
        # ---------------------------
        st.markdown("### 📊 Comparison of Vshale Methods")
        vshale_table = pd.DataFrame([
            ["Linear Gamma Ray", "Linear", "Formasi muda, homogenous", "Overestimate shale", "Sederhana & cepat", "Tidak akurat untuk batuan tua / laminated"],
            ["Larionov (Tertiary)", "Non-linear", "Tersier muda", "Linear GR overestimate", "Lebih konservatif", "Tidak untuk shale tua"],
            ["Larionov (Older Rocks)", "Non-linear", "Formasi tua, shale tua", "Linear GR underestimate", "Akurat untuk shale tua", "Tidak cocok shale muda"],
            ["Clavier", "Non-linear", "Karbonat / heterogen", "Linear bias", "Akurat untuk shale tipis / laminated", "Rumus lebih kompleks"],
            ["Steiber", "Non-linear", "Carbonate laminated / thin shale", "Linear overestimate", "Kurangi overestimation shale", "Tidak untuk sandstone murni"]
        ], columns=["Metode", "Linear/Non-linear", "Cocok Untuk", "Bias", "Kelebihan", "Kekurangan"])
        
        st.dataframe(vshale_table, use_container_width=True)

        method = st.selectbox(
            "Vsh Method:",
            [
                "Linear Gamma Ray",
                "Larionov (Tertiary)",
                "Larionov (Older Rocks)",
                "Clavier",
                "Steiber",
            ],
        )

        # --------------------------------------------------
        # LINEAR GAMMA RAY
        # --------------------------------------------------
        if method == "Linear Gamma Ray":

            st.subheader("🟫 Linear Gamma Ray Method")

            st.latex(
                r"V_{sh} = \frac{GR - GR_{min}}{GR_{max} - GR_{min}}"
            )

            st.markdown(
                """
                **Concept**  
                The Linear Gamma Ray method assumes a linear relationship between 
                gamma ray response and shale content. Clean formations produce 
                low GR values, while shale-rich zones produce high GR values.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Vₛₕ | Volume of shale |
                | GR | Measured gamma ray |
                | GRₘᵢₙ | Clean sand gamma ray |
                | GRₘₐₓ | Shale gamma ray |

                **Advantages**
                - Simple and fast to compute
                - Easy to understand and implement
                - Useful for quick-look evaluation

                **Limitations**
                - Overestimates shale in older formations
                - Assumes linear response (often unrealistic)
                - Sensitive to radioactive non-shale minerals

                **Typical Use**
                - Preliminary shale estimation
                - Young or unconsolidated formations

                **Reference**
                - Schlumberger Log Interpretation Principles (1989)
                """
            )

        # --------------------------------------------------
        # LARIONOV – TERTIARY ROCKS
        # --------------------------------------------------
        elif method == "Larionov (Tertiary)":

            st.subheader("🟫 Larionov Method – Tertiary Rocks")

            st.latex(
                r"V_{sh} = 0.083 \left(2^{3.7 I_{GR}} - 1\right)"
            )

            st.markdown(
                """
                **Concept**  
                Larionov proposed a non-linear correction to the linear GR method 
                for young (Tertiary) rocks, accounting for lower natural radioactivity 
                and less compacted shale.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Vₛₕ | Volume of shale |
                | I_GR | Gamma ray index |

                where:

                I_GR = (GR − GRₘᵢₙ) / (GRₘₐₓ − GRₘᵢₙ)

                **Advantages**
                - More realistic than linear GR
                - Suitable for young, unconsolidated sediments
                - Widely accepted industry correction

                **Limitations**
                - Not valid for older or compacted rocks
                - Requires good GRₘᵢₙ and GRₘₐₓ selection

                **Typical Use**
                - Tertiary sandstone reservoirs

                **Reference**
                - Larionov, V. V. (1969)
                """
            )

        # --------------------------------------------------
        # LARIONOV – OLDER ROCKS
        # --------------------------------------------------
        elif method == "Larionov (Older Rocks)":

            st.subheader("🟫 Larionov Method – Older Rocks")

            st.latex(
                r"V_{sh} = 0.33 \left(2^{2 I_{GR}} - 1\right)"
            )

            st.markdown(
                """
                **Concept**  
                This version of Larionov’s model accounts for increased natural 
                radioactivity and compaction in older formations, resulting in a 
                stronger non-linear response.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Vₛₕ | Volume of shale |
                | I_GR | Gamma ray index |

                **Advantages**
                - More accurate for pre-Tertiary formations
                - Reduces shale overestimation compared to linear GR
                - Industry standard for older reservoirs

                **Limitations**
                - Not suitable for young formations
                - Sensitive to GR baseline definition

                **Typical Use**
                - Paleozoic and Mesozoic reservoirs

                **Reference**
                - Larionov, V. V. (1969)
                """
            )

        # --------------------------------------------------
        # CLAVIER METHOD
        # --------------------------------------------------
        elif method == "Clavier":

            st.subheader("🟫 Clavier Method")

            st.latex(
                r"V_{sh} = 1.7 - \sqrt{3.38 - (I_{GR} + 0.7)^2}"
            )

            st.markdown(
                """
                **Concept**  
                The Clavier method introduces a stronger non-linear correction 
                to address gamma ray saturation in high-shale intervals, 
                improving shale estimation in mixed lithologies.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Vₛₕ | Volume of shale |
                | I_GR | Gamma ray index |

                **Advantages**
                - Reduces shale overestimation at high GR values
                - Better performance in laminated shaly sands
                - Smooth response across shale ranges

                **Limitations**
                - Empirical formulation
                - May underestimate shale in very clean sands

                **Typical Use**
                - Laminated shaly sand reservoirs

                **Reference**
                - Clavier et al. (1971)
                """
            )

        # --------------------------------------------------
        # STEIBER METHOD
        # --------------------------------------------------
        elif method == "Steiber":

            st.subheader("🟫 Steiber Method")

            st.latex(
                r"V_{sh} = \frac{I_{GR}}{3 - 2 I_{GR}}"
            )

            st.markdown(
                """
                **Concept**  
                The Steiber method corrects linear GR shale estimates by 
                reducing shale volume in moderately shaly formations, 
                assuming dispersed shale distribution.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Vₛₕ | Volume of shale |
                | I_GR | Gamma ray index |

                **Advantages**
                - Conservative shale estimation
                - Useful for dispersed shale systems
                - Simple non-linear correction

                **Limitations**
                - Not suitable for laminated shale
                - Can underestimate shale at high GR values

                **Typical Use**
                - Dispersed shale sandstones

                **Reference**
                - Steiber, S. J. (1970)
                """
            )
        # Show general warning for Vsh
        st.warning(
            """
            ⚠️ Vshale Interpretation Warning:

            - Ensure GRmin and GRmax are correctly selected from clean sand and pure shale intervals.
            - Incorrect GR endpoints will propagate significant errors into all downstream calculations.
            - Linear GR method tends to overestimate shale volume in older, compacted, or laminated formations.
            - Larionov Tertiary is valid only for young, unconsolidated formations.
            - Larionov Older Rocks should be used for older, compacted formations.
            - Clavier method is more conservative but may underestimate shale in clean sands.
            - Steiber method is suitable for dispersed shale but may be unreliable in clean sand or massive shale.
            - Always calibrate Vsh results with core data, cuttings, or geological interpretation when available.
            """
        )


    # ======================================================
    # POROSITY
    # ======================================================
    if calc_type == "Porosity":

        # ---------------------------
        # Tabel Perbandingan Metode Porosity
        # ---------------------------
        st.markdown("### 📊 Comparison of Porosity Methods")
        porosity_table = pd.DataFrame([
            ["Density Porosity", "Linear", "Bersih / clean sandstone", "Gas effect, shale bias", "Akurat di formasi bersih, langsung sensitif terhadap pori", "Tidak akurat jika gas atau shale dominan"],
            ["Sonic Porosity", "Linear", "Konsolidasi / consolidated rock", "Cementation & compaction", "Baik untuk karbonat dan formasi konsolidasi", "Terpengaruh kompaksi & tidak representatif untuk isolated porosity"],
            ["Neutron–Density Porosity", "Non-linear", "Mixed lithology", "Neutron overestimate shale", "Mengurangi efek gas & lithology, stabil", "Tetap mewakili total porositas, perlu koreksi gas"],
            ["Effective Porosity", "Non-linear", "Shaly sand reservoirs", "Bergantung pada Vsh estimation", "Mewakili pori yang interconnected, penting untuk Sw & permeabilitas", "Shale porosity sering diasumsikan, tidak ideal untuk karbonat bersih"]
        ], columns=["Metode", "Linear/Non-linear", "Cocok Untuk", "Bias", "Kelebihan", "Kekurangan"])
        
        st.dataframe(porosity_table, use_container_width=True)
        
        method = st.selectbox(
            "Porosity Method:",
            [
                "Density Porosity",
                "Sonic Porosity",
                "Neutron–Density Porosity",
                "Effective Porosity",
            ],
        )

        # --------------------------------------------------
        # DENSITY POROSITY
        # --------------------------------------------------
        if method == "Density Porosity":

            st.subheader("🟦 Density Porosity")

            st.latex(
                r"\phi_D = \frac{\rho_{ma} - \rho_b}{\rho_{ma} - \rho_f}"
            )

            st.markdown(
                """
                **Concept**  
                Density porosity estimates pore volume based on the contrast between 
                rock matrix density and measured bulk density. As porosity increases, 
                bulk density decreases due to the presence of lower-density fluids.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | φᴅ | Density porosity |
                | ρᵦ | Bulk density log (g/cc) |
                | ρₘₐ | Matrix density |
                | ρ𝒻 | Fluid density |

                **Advantages**
                - Highly accurate in clean formations
                - Directly sensitive to porosity changes
                - Industry standard porosity baseline

                **Limitations**
                - Strong gas effect
                - Sensitive to shale and heavy minerals
                - Requires correct matrix assumption

                **Typical Use**
                - Clean sandstone reservoirs
                """
            )

        # --------------------------------------------------
        # SONIC POROSITY
        # --------------------------------------------------
        elif method == "Sonic Porosity":

            st.subheader("🟦 Sonic Porosity")

            st.latex(
                r"\phi_S = \frac{\Delta t - \Delta t_{ma}}{\Delta t_f - \Delta t_{ma}}"
            )

            st.markdown(
                """
                **Concept**  
                Sonic porosity is derived from the acoustic travel time of compressional 
                waves. Sound waves travel slower through fluids than solid rock, making 
                transit time proportional to pore volume.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | φₛ | Sonic porosity |
                | Δt | Measured interval transit time |
                | Δtₘₐ | Matrix travel time |
                | Δt𝒻 | Fluid travel time |

                **Advantages**
                - Less sensitive to gas than density
                - Effective in consolidated formations
                - Useful in carbonate reservoirs

                **Limitations**
                - Affected by cementation and compaction
                - Does not represent isolated porosity
                - Requires shale correction

                **Typical Use**
                - Consolidated sandstone and carbonates
                """
            )

        # --------------------------------------------------
        # NEUTRON–DENSITY POROSITY
        # --------------------------------------------------
        elif method == "Neutron–Density Porosity":

            st.subheader("🟦 Neutron–Density Porosity")

            st.latex(
                r"\phi_{ND} = \sqrt{\frac{\phi_N^2 + \phi_D^2}{2}}"
            )

            st.markdown(
                """
                **Concept**  
                This method combines neutron porosity (hydrogen index response) and 
                density porosity to reduce lithology and gas effects. It provides a 
                stable estimate of total porosity.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | φᴺᴰ | Neutron–density porosity |
                | φᴺ | Neutron porosity |
                | φᴰ | Density porosity |

                **Advantages**
                - Reduces gas and lithology effects
                - Stable across mixed lithologies
                - Widely used industry standard

                **Limitations**
                - Neutron overestimates porosity in shale
                - Still represents total porosity
                - Requires gas correction for accuracy

                **Typical Use**
                - General reservoir evaluation
                """
            )

        # --------------------------------------------------
        # EFFECTIVE POROSITY
        # --------------------------------------------------
        elif method == "Effective Porosity":

            st.subheader("🟦 Effective Porosity")

            st.latex(
                r"\phi_e = \phi_t - V_{sh} \cdot \phi_{sh}"
            )

            st.markdown(
                """
                **Concept**  
                Effective porosity removes shale-bound pore volume that does not 
                contribute to fluid flow. It represents the interconnected pore system 
                responsible for permeability and hydrocarbon storage.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | φₑ | Effective porosity |
                | φₜ | Total porosity |
                | Vₛₕ | Volume shale |
                | φₛₕ | Shale porosity (assumed) |

                **Advantages**
                - More representative of reservoir quality
                - Essential for Sw and permeability calculations
                - Suitable for shaly sand reservoirs

                **Limitations**
                - Depends on accurate Vsh estimation
                - Shale porosity often assumed
                - Not ideal for clean carbonates

                **Typical Use**
                - Shaly sand reservoirs
                """
            )

        # Show general warning for Porosity
        st.warning(
            """
            ⚠️ Porosity Interpretation Warning:

            - Accurate matrix density, fluid density, shale volume, and lithology assumptions are critical.
            - Density porosity is highly sensitive to gas effect, shale content, and heavy minerals.
            - Sonic porosity is influenced by compaction, cementation, and lithology variations.
            - Neutron-density porosity tends to overestimate porosity in shaly formations.
            - Total porosity includes bound water and shale porosity; effective porosity is more relevant for reservoir evaluation.
            - Incorrect shale correction can significantly impact effective porosity estimates.
            - Always validate porosity using core measurements or NMR data when available.
            """
        )

    # ======================================================
    # WATER SATURATION (Sw)
    # ======================================================
    if calc_type == "Water Saturation (Sw)":

        # ---------------------------
        # Tabel Perbandingan Metode Sw
        # ---------------------------
        st.markdown("### 📊 Comparison of Water Saturation (Sw) Methods")
        sw_table = pd.DataFrame([
            ["Archie", "Linear", "Clean sandstone", "Tidak memperhitungkan shale", "Sederhana & cepat, industry standard", "Tidak valid untuk shale, asumsi wetting uniform"],
            ["Simandoux", "Non-linear", "Moderately shaly sand", "Sensitif terhadap distribusi shale", "Memperhitungkan konduktivitas shale", "Kurang akurat untuk laminated shale, perlu Rsh yang baik"],
            ["Indonesian", "Non-linear", "Laminated & dispersed shale", "Empirical, sensitif terhadap Rsh", "Perbaikan koreksi shale non-linear", "Memerlukan estimasi porosity yang baik, empirical"],
            ["Dual Water", "Non-linear", "Shaly sands with bound water", "Tergantung estimasi bound water", "Pisahkan bound & free water, sesuai dengan NMR", "Lebih kompleks, memerlukan estimasi bound water"],
            ["Waxman–Smits", "Non-linear", "Shaly sands with clay", "Sangat sensitif terhadap parameter clay", "Koreksi shale paling rigorus, termasuk Qv", "Perlu pengukuran atau estimasi Qv, kalibrasi kompleks"]
        ], columns=["Metode", "Linear/Non-linear", "Cocok Untuk", "Bias", "Kelebihan", "Kekurangan"])
        
        st.dataframe(sw_table, use_container_width=True)

        method = st.selectbox(
            "Water Saturation Method:",
            [
                "Archie",
                "Simandoux",
                "Indonesian",
                "Dual Water",
                "Waxman–Smits",
            ],
        )

        # --------------------------------------------------
        # ARCHIE
        # --------------------------------------------------
        if method == "Archie":

            st.subheader("🟦 Archie Water Saturation")

            st.latex(
                r"S_w = \left(\frac{a R_w}{\phi^m R_t}\right)^{1/n}"
            )

            st.markdown(
                """
                **Concept**  
                Archie’s equation describes electrical conduction in clean, 
                water-wet sandstone where current flows only through formation water. 
                Hydrocarbon presence increases resistivity, allowing estimation of 
                water saturation.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | S_w | Water saturation |
                | R_t | True formation resistivity |
                | R_w | Formation water resistivity |
                | φ | Porosity |
                | a | Tortuosity factor |
                | m | Cementation exponent |
                | n | Saturation exponent |

                **Advantages**
                - Simple and robust
                - Industry baseline Sw model
                - Works well in clean formations

                **Limitations**
                - Invalid in shaly formations
                - Assumes uniform wettability
                - Overestimates hydrocarbon saturation when shale is present

                **Typical Use**
                - Clean sandstone reservoirs

                **Reference**
                - Archie, G. E. (1942)
                """
            )

        # --------------------------------------------------
        # SIMANDOUX
        # --------------------------------------------------
        elif method == "Simandoux":

            st.subheader("🟦 Simandoux Water Saturation")

            st.latex(
                r"S_w = \sqrt{\left(\frac{V_{sh}}{2R_{sh}}\right)^2 + "
                r"\frac{a R_w}{\phi^m R_t}} - \frac{V_{sh}}{2R_{sh}}"
            )

            st.markdown(
                """
                **Concept**  
                The Simandoux model accounts for both shale conductivity and 
                formation water conductivity, making it suitable for shaly sand 
                reservoirs with dispersed shale.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | S_w | Water saturation |
                | Vₛₕ | Volume of shale |
                | Rₛₕ | Shale resistivity |
                | R_t | True formation resistivity |
                | R_w | Formation water resistivity |
                | φ | Porosity |
                | a, m, n | Archie parameters |

                **Advantages**
                - Accounts for shale conductivity
                - Simple extension of Archie
                - Suitable for moderately shaly sands

                **Limitations**
                - Assumes uniform shale distribution
                - Less accurate for laminated shale
                - Sensitive to Rsh estimation

                **Typical Use**
                - Dispersed shaly sand reservoirs

                **Reference**
                - Simandoux, P. (1963)
                """
            )

        # --------------------------------------------------
        # INDONESIAN
        # --------------------------------------------------
        elif method == "Indonesian":

            st.subheader("🟦 Indonesian Water Saturation")

            st.latex(
                r"S_w = \left[\frac{1}{\sqrt{R_t}}"
                r"\left(\frac{V_{sh}^{1 - V_{sh}/2}}{\sqrt{R_{sh}}}"
                r"+ \sqrt{\frac{\phi^m}{a R_w}}\right)\right]^{2/n}"
            )

            st.markdown(
                """
                **Concept**  
                The Indonesian model improves shale correction by considering 
                both shale volume and shale resistivity in a non-linear manner. 
                It performs well in formations with laminated and dispersed shale.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | S_w | Water saturation |
                | Vₛₕ | Volume of shale |
                | Rₛₕ | Shale resistivity |
                | R_t | True formation resistivity |
                | R_w | Formation water resistivity |
                | φ | Porosity |
                | a, m, n | Archie parameters |

                **Advantages**
                - Works well in laminated shale
                - More realistic shale correction
                - Widely used in Southeast Asia

                **Limitations**
                - Empirical formulation
                - Sensitive to shale resistivity
                - Requires good porosity estimate

                **Typical Use**
                - Laminated shaly sand reservoirs

                **Reference**
                - Poupon & Leveaux (1971)
                """
            )

        # --------------------------------------------------
        # DUAL WATER
        # --------------------------------------------------
        elif method == "Dual Water":

            st.subheader("🟦 Dual Water Model")

            st.latex(
                r"S_w = S_{wb} + S_{wf}"
            )

            st.markdown(
                """
                **Concept**  
                The Dual Water model separates formation water into bound water 
                (associated with clay) and free water (movable). Electrical 
                conduction occurs through both components.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | S_w | Total water saturation |
                | S_wb | Bound water saturation |
                | S_wf | Free water saturation |
                | R_w | Free water resistivity |
                | R_wb | Bound water resistivity |
                | φ | Porosity |
                | Vₛₕ | Volume of shale |

                **Advantages**
                - Physically meaningful clay-water separation
                - Suitable for shaly sand reservoirs
                - Compatible with NMR data

                **Limitations**
                - Requires bound water estimation
                - More complex than Archie
                - Sensitive to Vsh accuracy

                **Typical Use**
                - Shaly sands with bound water effects

                **Reference**
                - Clavier, Coates & Dumanoir (1984)
                """
            )

        # --------------------------------------------------
        # WAXMAN–SMITS
        # --------------------------------------------------
        elif method == "Waxman–Smits":

            st.subheader("🟦 Waxman–Smits Model")

            st.latex(
                r"\frac{1}{R_t} = \frac{S_w^n}{a \phi^m}"
                r"\left(\frac{1}{R_w} + B Q_v\right)"
            )

            st.markdown(
                """
                **Concept**  
                The Waxman–Smits model includes clay cation exchange capacity (CEC) 
                through the Qv parameter, accounting for additional electrical 
                conduction from clay-bound ions.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | S_w | Water saturation |
                | Q_v | Cation exchange capacity per pore volume |
                | B | Equivalent conductance of exchange cations |
                | R_t | True formation resistivity |
                | R_w | Formation water resistivity |
                | φ | Porosity |
                | a, m, n | Archie parameters |

                **Advantages**
                - Most rigorous shaly-sand model
                - Explicit clay conductivity treatment
                - Works well with core-calibrated Qv

                **Limitations**
                - Requires Qv measurement or estimation
                - Highly sensitive to clay parameters
                - Complex calibration

                **Typical Use**
                - Shaly sands with core or NMR data

                **Reference**
                - Waxman & Smits (1968)
                """
            )
        # Show general warning for Sw
        st.warning(
            """
            ⚠️ Water Saturation Interpretation Warning:

            - Water saturation is highly sensitive to porosity, shale volume, formation water resistivity (Rw), and shale resistivity (Rsh).
            - Archie equation is valid only in clean formations and may overestimate hydrocarbon saturation in shaly sands.
            - Simandoux model requires accurate shale resistivity and may be unreliable in laminated formations.
            - Indonesian model performs well in shaly sands but requires reliable shale parameters.
            - Dual Water model requires accurate bound water estimation.
            - Waxman–Smits model is highly sensitive to cation exchange capacity (Qv).
            - Incorrect input parameters will significantly impact hydrocarbon saturation estimates.
            - Calibration with core data, production data, or NMR is strongly recommended.
            """
        )

    
    # ======================================================
    # PERMEABILITY (k)
    # ======================================================
    elif calc_type == "Permeability":

        # ---------------------------
        # Tabel Perbandingan Metode Permeability
        # ---------------------------
        st.markdown("### 📊 Comparison of Permeability Methods (k)")
        k_table = pd.DataFrame([
            ["Timur", "Empirical", "Sandstone, clean to moderate shaly", "Sensitif terhadap Swirr", "Sederhana & cepat, industry standard", "Kurang akurat di carbonates, perlu Swirr"],
            ["Coates", "Empirical", "Sandstone, NMR data", "Sensitif terhadap Swirr", "Memperhitungkan konektivitas pori, cocok NMR", "Perlu Swirr, asumsi water-wet"],
            ["Coates–Dumanoir", "Empirical", "Beragam lithologi, bisa kalibrasi", "Tergantung kalibrasi", "Fleksibel untuk berbagai lithologi", "Koefisien empiris perlu kalibrasi, risiko overfitting"],
            ["Wyllie–Rose", "Empirical", "Clean hydrocarbon zones", "Oversimplified physics", "Sederhana, menekankan mobilitas hidrokarbon", "Kurang akurat di shaly sands, tidak valid water-wet"],
            ["SDR (NMR)", "Physically-based", "NMR-logged wells", "Perlu kalibrasi T2", "Basis fisik kuat, cocok lithologi kompleks", "Memerlukan NMR log, sensitif T2 cutoff"],
            ["Morris–Biggs", "Empirical", "Quick-look sandstone permeability", "Sensitif terhadap Sw error", "Sederhana & intuitif", "Terbatas dasar teoritis, formation dependent"],
            ["Carman–Kozeny", "Physically-based", "Unconsolidated sands", "Asumsi uniform grain packing", "Fisik kuat, bergantung ukuran butir", "Tidak cocok batuan semen, perlu ukuran butir"],
            ["Lucia (Rock Fabric)", "Empirical", "Carbonate reservoirs", "Tergantung klasifikasi rock fabric", "Menghubungkan pori dan rock fabric, validasi empiris", "Tidak cocok untuk sandstone, kalibrasi empiris diperlukan"]
        ], columns=["Metode", "Tipe", "Cocok Untuk", "Bias", "Kelebihan", "Kekurangan"])
        
        st.dataframe(k_table, use_container_width=True)

        method = st.selectbox(
            "Permeability Method:",
            [
                "Timur",
                "Coates",
                "Coates–Dumanoir",
                "Wyllie–Rose",
                "SDR (NMR)",
                "Morris–Biggs",
                "Carman–Kozeny",
                "Lucia (Rock Fabric)",
            ],
        )

        # --------------------------------------------------
        # TIMUR
        # --------------------------------------------------
        if method == "Timur":

            st.subheader("🟦 Timur Permeability")

            st.latex(
                r"k = 0.136 \frac{\phi^{4.4}}{S_{wirr}^2}"
            )

            st.markdown(
                """
                **Concept**  
                Timur’s equation is an empirical permeability model derived from 
                core data, relating permeability to porosity and irreducible 
                water saturation.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability (mD) |
                | φ | Porosity |
                | Sᵥᵢᵣᵣ | Irreducible water saturation |

                **Advantages**
                - Simple and fast
                - Widely used industry correlation
                - Good first-pass permeability estimate

                **Limitations**
                - Empirical (formation dependent)
                - Sensitive to Swirr accuracy
                - Less reliable in carbonates

                **Typical Use**
                - Clean to moderately shaly sandstones

                **Reference**
                - Timur, A. (1968)
                """
            )

        # --------------------------------------------------
        # COATES
        # --------------------------------------------------
        elif method == "Coates":

            st.subheader("🟦 Coates Permeability")

            st.latex(
                r"k = 100 \phi^4 \left(\frac{BVM}{BVI}\right)^2"
            )

            st.markdown(
                """
                **Concept**  
                The Coates model uses movable and bound fluid volumes to estimate 
                permeability, emphasizing pore connectivity rather than total 
                porosity alone.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability (mD) |
                | φ | Porosity |
                | BVM | Bulk volume movable fluid |
                | BVI | Bulk volume irreducible fluid |

                **Advantages**
                - Sensitive to pore connectivity
                - Good correlation with flow capacity
                - Compatible with NMR interpretations

                **Limitations**
                - Requires Swirr estimation
                - Assumes water-wet conditions
                - Less effective in fractured reservoirs

                **Typical Use**
                - Sandstone reservoirs

                **Reference**
                - Coates et al. (1981)
                """
            )

        # --------------------------------------------------
        # COATES–DUMANOIR
        # --------------------------------------------------
        elif method == "Coates–Dumanoir":

            st.subheader("🟦 Coates–Dumanoir Permeability")

            st.latex(
                r"k = a \phi^b \left(\frac{1 - S_w}{S_w}\right)^c"
            )

            st.markdown(
                """
                **Concept**  
                An extension of the Coates model that introduces tunable 
                coefficients to adapt permeability estimation to different 
                rock types and reservoir conditions.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability (mD) |
                | φ | Porosity |
                | S_w | Water saturation |
                | a | Empirical coefficient |
                | b | Porosity exponent |
                | c | Saturation exponent |

                **Advantages**
                - Flexible calibration
                - Suitable for different lithologies
                - Captures non-linear Sw effects

                **Limitations**
                - Empirical coefficients require calibration
                - Sensitive to Sw noise
                - Overfitting risk

                **Typical Use**
                - Calibrated reservoir models

                **Reference**
                - Coates & Dumanoir (1974)
                """
            )

        # --------------------------------------------------
        # WYLLIE–ROSE
        # --------------------------------------------------
        elif method == "Wyllie–Rose":

            st.subheader("🟦 Wyllie–Rose Permeability")

            st.latex(
                r"k = a \phi^b (1 - S_w)"
            )

            st.markdown(
                """
                **Concept**  
                The Wyllie–Rose model links permeability to effective porosity 
                and hydrocarbon saturation, assuming flow occurs primarily 
                through hydrocarbon-filled pores.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability (mD) |
                | φ | Porosity |
                | S_w | Water saturation |
                | a | Empirical coefficient |
                | b | Porosity exponent |

                **Advantages**
                - Simple formulation
                - Highlights hydrocarbon mobility
                - Easy calibration

                **Limitations**
                - Oversimplified physics
                - Not valid in water-wet reservoirs
                - Less accurate in shaly sands

                **Typical Use**
                - Clean hydrocarbon-bearing zones

                **Reference**
                - Wyllie & Rose (1950)
                """
            )

        # --------------------------------------------------
        # SDR (NMR)
        # --------------------------------------------------
        elif method == "SDR (NMR)":

            st.subheader("🟦 SDR (NMR) Permeability")

            st.latex(
                r"k = a \phi^m T_2^n"
            )

            st.markdown(
                """
                **Concept**  
                The Schlumberger-Doll Research (SDR) model estimates permeability 
                using NMR T2 relaxation times, linking pore size distribution 
                to fluid flow capacity.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability (mD) |
                | φ | NMR porosity |
                | T₂ | Log mean T2 relaxation time |
                | a | Calibration constant |
                | m | Porosity exponent |
                | n | T2 exponent |

                **Advantages**
                - Strong physical basis
                - Independent of resistivity
                - Excellent for complex lithologies

                **Limitations**
                - Requires NMR log
                - Needs calibration
                - Sensitive to T2 cutoff selection

                **Typical Use**
                - NMR-logged wells

                **Reference**
                - Kenyon et al. (1988)
                """
            )

        # --------------------------------------------------
        # MORRIS–BIGGS
        # --------------------------------------------------
        elif method == "Morris–Biggs":

            st.subheader("🟦 Morris–Biggs Permeability")

            st.latex(
                r"k = a \phi^b \left(\frac{1 - S_w}{S_w}\right)"
            )

            st.markdown(
                """
                **Concept**  
                Morris–Biggs is an empirical permeability correlation emphasizing 
                the contrast between hydrocarbon and water saturation.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability (mD) |
                | φ | Porosity |
                | S_w | Water saturation |
                | a | Empirical coefficient |
                | b | Porosity exponent |

                **Advantages**
                - Simple and intuitive
                - Useful for trend analysis
                - Easy to implement

                **Limitations**
                - Empirical and formation dependent
                - Sensitive to Sw errors
                - Limited theoretical basis

                **Typical Use**
                - Quick-look permeability estimation

                **Reference**
                - Morris & Biggs (1967)
                """
            )

        # --------------------------------------------------
        # CARMAN–KOZENY
        # --------------------------------------------------
        elif method == "Carman–Kozeny":

            st.subheader("🟦 Carman–Kozeny Permeability")

            st.latex(
                r"k = \frac{\phi^3}{C (1 - \phi)^2} d^2"
            )

            st.markdown(
                """
                **Concept**  
                A classical physical model describing fluid flow through a 
                packed granular medium, relating permeability to pore geometry 
                and grain size.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability |
                | φ | Porosity |
                | d | Grain diameter |
                | C | Kozeny constant |

                **Advantages**
                - Strong physical foundation
                - Grain-size dependent
                - Useful for unconsolidated sands

                **Limitations**
                - Assumes uniform grain packing
                - Not suitable for cemented rocks
                - Requires grain size estimate

                **Typical Use**
                - Unconsolidated sand reservoirs

                **Reference**
                - Carman (1937), Kozeny (1927)
                """
            )

        # --------------------------------------------------
        # LUCIA (ROCK FABRIC)
        # --------------------------------------------------
        elif method == "Lucia (Rock Fabric)":

            st.subheader("🟦 Lucia Rock Fabric Permeability")

            st.latex(
                r"k = 10^{(6\phi - RF)}"
            )

            st.markdown(
                """
                **Concept**  
                Lucia’s model links permeability to porosity and rock fabric 
                number, representing pore-throat size and connectivity in 
                carbonate reservoirs.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | k | Permeability (mD) |
                | φ | Porosity |
                | RF | Rock fabric number |

                **Advantages**
                - Excellent for carbonate reservoirs
                - Captures pore structure effects
                - Empirically validated

                **Limitations**
                - Requires rock fabric classification
                - Not suitable for sandstones
                - Empirical calibration needed

                **Typical Use**
                - Carbonate reservoir evaluation

                **Reference**
                - Lucia, F. J. (1995)
                """
            )

        # Show general warning for Permeability
        st.warning(
            """
            ⚠️ Permeability Interpretation Warning:

            - Permeability estimates are indirect and highly dependent on porosity, water saturation, and rock fabric assumptions.
            - Timur and Coates models are sensitive to irreducible water saturation (Swirr).
            - Coates-Dumanoir model contains empirical coefficients that require local calibration.
            - Wyllie-Rose model is simplified and may not be valid in shaly or complex lithologies.
            - SDR model requires NMR log data and proper T2 cutoff selection.
            - Morris-Biggs model is empirical and sensitive to input uncertainties.
            - Carman-Kozeny requires reliable grain size and pore geometry assumptions.
            - Lucia model requires rock fabric classification and may not apply to all reservoir types.
            - Always calibrate permeability with core measurements when available.
            """
        )

    
    # ======================================================
    # Qv CORRELATIONS
    # ======================================================
    elif calc_type == "Qv Correlations":

        # Tabel Perbandingan Metode Qv
        # ---------------------------
        st.markdown("### 📊 Comparison of Qv Correlations Methods")
        qv_table = pd.DataFrame([
            ["Juhasz", "Empirical", "Shale-dominated formations", "Mengabaikan porosity", "Sederhana & cepat, stabil untuk quick-look", "Tidak mempertimbangkan porosity, overestimate di tight sands"],
            ["Hill", "Empirical", "Tight shaly sands", "Sensitif pada porosity rendah", "Memperhitungkan porosity, lebih realistis", "Qv bisa tidak realistis jika porosity < 0.05, perlu QC porosity"],
            ["Fertl", "Empirical", "Shale-dominated formations", "Bias konservatif", "Konsservatif, menghasilkan Qv lebih tinggi", "Mengabaikan efek porosity, tidak cocok clean sands"]
        ], columns=["Metode", "Tipe", "Cocok Untuk", "Bias", "Kelebihan", "Kekurangan"])

        st.dataframe(qv_table, use_container_width=True)

        method = st.selectbox(
            "Qv Estimation Method:",
            [
                "Juhasz",
                "Hill",
                "Fertl",
            ],
        )

        # --------------------------------------------------
        # JUHASZ
        # --------------------------------------------------
        if method == "Juhasz":

            st.subheader("🟦 Qv – Juhasz Correlation")

            st.latex(
                r"Q_v = 0.3 \cdot V_{sh}"
            )

            st.markdown(
                """
                **Concept**  
                Juhasz correlation estimates Qv directly from shale volume.
                It assumes clay content is the dominant control on cation
                exchange capacity and ignores porosity variation.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Qᵥ | Cation exchange capacity per pore volume (meq/ml) |
                | Vₛₕ | Volume shale |

                **Advantages**
                - Simple and robust
                - Requires minimal input
                - Stable for quick-look analysis

                **Limitations**
                - Ignores porosity effects
                - Overestimates Qv in tight sands
                - Not suitable for mixed clay types

                **Typical Use**
                - Screening Waxman–Smits
                - Data-limited environments

                **Reference**
                - Juhasz, I. (1981), *Clay conductivity and shale evaluation*
                """
            )

        # --------------------------------------------------
        # HILL
        # --------------------------------------------------
        elif method == "Hill":

            st.subheader("🟦 Qv – Hill Correlation")

            st.latex(
                r"Q_v = \frac{0.08 \cdot V_{sh}}{\phi}"
            )

            st.markdown(
                """
                **Concept**  
                Hill correlation introduces porosity into Qv estimation.
                It recognizes that clay charge concentration increases
                as pore volume decreases.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Qᵥ | Cation exchange capacity per pore volume |
                | Vₛₕ | Volume shale |
                | φ | Porosity |

                **Advantages**
                - Accounts for porosity effects
                - More realistic in tight formations
                - Better sensitivity than Juhasz

                **Limitations**
                - Highly sensitive at low porosity
                - Can produce unrealistically high Qv
                - Requires porosity quality control

                **Typical Use**
                - Tight shaly sand reservoirs
                - Advanced Waxman–Smits analysis

                ⚠️ **Warning**  
                If φ < 0.05, Qv may become unstable.

                **Reference**
                - Hill, H.J. (1985), *Shaly sand evaluation techniques*
                """
            )

        # --------------------------------------------------
        # FERTL
        # --------------------------------------------------
        elif method == "Fertl":

            st.subheader("🟦 Qv – Fertl Correlation")

            st.latex(
                r"Q_v = 0.4 \cdot V_{sh}"
            )

            st.markdown(
                """
                **Concept**  
                Fertl correlation assumes higher clay exchange capacity
                compared to Juhasz. It is more conservative and typically
                yields larger Qv values.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Qᵥ | Cation exchange capacity per pore volume |
                | Vₛₕ | Volume shale |

                **Advantages**
                - Conservative estimation
                - Useful for highly shaly formations
                - Simple implementation

                **Limitations**
                - May overestimate Sw
                - Ignores porosity effects
                - Not suitable for clean sands

                **Typical Use**
                - Shale-dominated intervals
                - Risk-averse saturation estimates

                **Reference**
                - Fertl, W.H. (1975), *Shaly sand analysis*
                """
            )

        st.warning(
            "⚠️ High Qv values (>2.0 meq/ml) indicate dominant clay conductivity. "
            "Waxman–Smits Sw becomes highly sensitive and should be validated "
            "with core or NMR data."
        )

        # Show general warning for Qv
        st.warning(
            """
            ⚠️ Cation Exchange Capacity (Qv) Warning:

            - High Qv values (>2 meq/ml) significantly impact Waxman–Smits water saturation results.
            - Juhasz model does not include porosity explicitly and may overestimate Qv in tight formations.
            - Hill model becomes unstable at very low porosity (<0.05).
            - Fertl model ignores porosity and may not be valid for clean formations.
            - Qv estimation from logs is indirect and contains uncertainty.
            - Core measurements or NMR calibration are strongly recommended for reliable results.
            """
        )

    # ======================================================
    # OTHER CALCULATIONS
    # ======================================================
    elif calc_type == "Other Calculations":

        method = st.selectbox(
            "Other Calculation Method:",
            [
                "Bulk Volume Water (BVW)",
                "Hydrocarbon Saturation",
                "Net Pay",
            ],
        )

        # --------------------------------------------------
        # BULK VOLUME WATER
        # --------------------------------------------------
        if method == "Bulk Volume Water (BVW)":

            st.subheader("🟦 Bulk Volume Water (BVW)")

            st.latex(
                r"BVW = \phi \cdot S_w"
            )

            st.markdown(
                """
                **Concept**  
                Bulk Volume Water (BVW) represents the fraction of rock volume 
                occupied by water. It combines porosity and water saturation 
                into a single indicator of irreducible water content.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | BVW | Bulk volume water |
                | φ | Porosity |
                | S_w | Water saturation |

                **Advantages**
                - Simple reservoir quality indicator
                - Independent of porosity magnitude
                - Useful for identifying irreducible water zones

                **Limitations**
                - Does not distinguish movable vs bound water
                - Sensitive to Sw uncertainty
                - Not a direct flow indicator

                **Typical Use**
                - Determining irreducible water saturation
                - Net pay screening

                **Reference**
                - Archie (1942)
                """
            )

        # --------------------------------------------------
        # HYDROCARBON SATURATION
        # --------------------------------------------------
        elif method == "Hydrocarbon Saturation":

            st.subheader("🟦 Hydrocarbon Saturation")

            st.latex(
                r"S_h = 1 - S_w"
            )

            st.markdown(
                """
                **Concept**  
                Hydrocarbon saturation represents the fraction of pore space 
                occupied by hydrocarbons (oil or gas). It is complementary 
                to water saturation.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | S_h | Hydrocarbon saturation |
                | S_w | Water saturation |

                **Advantages**
                - Direct interpretation of hydrocarbon presence
                - Simple and intuitive
                - Used in volumetric calculations

                **Limitations**
                - Assumes two-phase system (oil/gas + water)
                - Does not distinguish oil vs gas
                - Depends entirely on Sw accuracy

                **Typical Use**
                - Hydrocarbon volume estimation
                - Pay zone evaluation

                **Reference**
                - Archie (1942)
                """
            )

        # --------------------------------------------------
        # NET PAY
        # --------------------------------------------------
        elif method == "Net Pay":

            st.subheader("🟦 Net Pay Determination")

            st.latex(
                r"""
                NetPay =
                (V_{sh} < V_{sh}^{cut})
                \cap
                (\phi > \phi^{cut})
                \cap
                (S_w < S_w^{cut})
                """
            )

            st.markdown(
                """
                **Concept**  
                Net pay identifies reservoir intervals that meet minimum 
                requirements for shale content, porosity, and water saturation.
                It is a logical (Boolean) classification rather than a physical equation.

                **Parameters**
                | Symbol | Description |
                |------|-------------|
                | Vₛₕ | Volume shale |
                | φ | Porosity |
                | S_w | Water saturation |
                | Vₛₕᶜᵘᵗ | Shale cutoff |
                | φᶜᵘᵗ | Porosity cutoff |
                | S_wᶜᵘᵗ | Water saturation cutoff |

                **Advantages**
                - Integrates multiple petrophysical criteria
                - Flexible cutoff selection
                - Essential for reserves estimation

                **Limitations**
                - Cutoffs are subjective
                - Sensitive to input log quality
                - Binary output ignores gradational quality

                **Typical Use**
                - Pay zone mapping
                - Net-to-gross calculations

                **Reference**
                - Rider (1996), Asquith & Krygowski (2004)
                """
            )