"""
50 Standardized Technical MCQs for Food Technology Domain
Includes:
- 20 Easy level questions
- 20 Medium level questions
- 10 Hard level questions
All tagged with balanced, uniform-length answer options, correct key, and technical explanation.
"""

def get_food_tech_questions():
    return [
        # ==================== EASY QUESTIONS (1-20) ====================
        {
            "question_text": "What does the acronym 'HACCP' stand for in food safety management?",
            "option_a": "Hazard Analysis Critical Control Point",
            "option_b": "Health Assessment Chemical Control Plan",
            "option_c": "Hygiene Audit Certified Control Policy",
            "option_d": "Hazard Audit Consumer Compliance Process",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "HACCP stands for Hazard Analysis and Critical Control Point, a systematic preventive approach to food safety."
        },
        {
            "question_text": "Which regulatory body enforces food safety standards and licensing across India?",
            "option_a": "FDA (Food & Drug Agency)",
            "option_b": "FSSAI (Food Authority India)",
            "option_c": "EFSA (European Food Body)",
            "option_d": "USDA (Dept of Agriculture)",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "The Food Safety and Standards Authority of India (FSSAI) regulates manufacture, storage, distribution, and sale of food in India."
        },
        {
            "question_text": "What is the standard temperature-time combination used for HTST (High-Temperature Short-Time) milk pasteurization?",
            "option_a": "63 C for 30 minutes",
            "option_b": "72 C for 15 seconds",
            "option_c": "100 C for 10 minutes",
            "option_d": "135 C for 25 seconds",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "HTST pasteurization heats milk to at least 72 degrees C (161 F) for 15 seconds to destroy vegetative pathogens."
        },
        {
            "question_text": "Which enzyme in milk is routinely tested to verify the effectiveness of pasteurization?",
            "option_a": "Alpha-Amylase",
            "option_b": "Alkaline Phosphatase",
            "option_c": "Pancreatic Lipase",
            "option_d": "Pepsin Hydrolase",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Alkaline phosphatase is slightly more heat-resistant than Coxiella burnetii, making its inactivation a standard pasteurization check."
        },
        {
            "question_text": "Which parameter measures the availability of free moisture for microbial growth in food products?",
            "option_a": "Total Moisture Content (%)",
            "option_b": "Water Activity Index (aw)",
            "option_c": "Relative Humidity Level (%)",
            "option_d": "Osmotic Pressure Value (atm)",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Water activity (aw) measures unbound water available for biological and chemical reactions, ranging from 0 to 1.0."
        },
        {
            "question_text": "Which mild heat treatment is applied to vegetables before freezing to inactivate spoilage enzymes?",
            "option_a": "Blanching",
            "option_b": "Sterilizing",
            "option_c": "Curing",
            "option_d": "Smoking",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "Blanching briefly exposes fruits or vegetables to boiling water or steam to denature enzymes like polyphenol oxidase and peroxidase."
        },
        {
            "question_text": "What chemical reaction between reducing sugars and amino acids produces brown pigments and cooked flavors during baking?",
            "option_a": "Enzymatic Browning",
            "option_b": "Maillard Reaction",
            "option_c": "Saponification",
            "option_d": "Hydrogenation",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "The Maillard reaction is a non-enzymatic reaction between amino groups and reducing sugars yielding melanoidins and aroma compounds."
        },
        {
            "question_text": "Which laboratory method is the standard reference technique for determining total crude protein via nitrogen measurement?",
            "option_a": "Soxhlet Method",
            "option_b": "Kjeldahl Method",
            "option_c": "Benedict Method",
            "option_d": "Fehling Method",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "The Kjeldahl method digests organic nitrogen into ammonium sulfate and calculates crude protein using conversion factors (e.g., 6.25)."
        },
        {
            "question_text": "Which analytical extraction procedure is commonly used to quantify crude fat content in dried food samples?",
            "option_a": "Kjeldahl Digestion",
            "option_b": "Soxhlet Extraction",
            "option_c": "Muffle Furnace Ash",
            "option_d": "Karl Fischer Test",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Soxhlet extraction uses continuous refluxing organic solvent (such as petroleum ether or hexane) to extract lipids from solids."
        },
        {
            "question_text": "Which dangerous anaerobic spore-forming bacterium produces lethal neurotoxin in improperly canned low-acid foods?",
            "option_a": "Lactobacillus acidophilus",
            "option_b": "Clostridium botulinum",
            "option_c": "Saccharomyces cerevisiae",
            "option_d": "Streptococcus thermophilus",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Clostridium botulinum thrives in anaerobic low-acid environments (pH > 4.6) and forms heat-resistant spores and botulinum toxin."
        },
        {
            "question_text": "What pH threshold separates 'acid foods' from 'low-acid foods' in thermal canning regulations?",
            "option_a": "pH 3.2",
            "option_b": "pH 4.6",
            "option_c": "pH 6.0",
            "option_d": "pH 7.0",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "C. botulinum spores cannot germinate or produce toxin at or below pH 4.6, making 4.6 the critical regulatory cutoff."
        },
        {
            "question_text": "Which preservation method removes moisture directly by sublimating ice from a frozen product under deep vacuum?",
            "option_a": "Spray Drying",
            "option_b": "Freeze Drying",
            "option_c": "Drum Drying",
            "option_d": "Tunnel Drying",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Freeze drying (lyophilization) preserves structure, color, and volatile nutrients by sublimating ice directly to vapor."
        },
        {
            "question_text": "What type of food additive prevents oil-and-water phases from separating in products like mayonnaise and ice cream?",
            "option_a": "Emulsifier",
            "option_b": "Acidulant",
            "option_c": "Humectant",
            "option_d": "Sequestrant",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "Emulsifiers (such as lecithin and mono-diglycerides) lower interfacial tension to stabilize oil-water dispersions."
        },
        {
            "question_text": "Which vitamin is commonly known as ascorbic acid and acts as an antioxidant preventing enzymatic browning in cut fruits?",
            "option_a": "Vitamin A",
            "option_b": "Vitamin C",
            "option_c": "Vitamin D",
            "option_d": "Vitamin K",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Ascorbic acid (Vitamin C) reduces quinones back to diphenols, inhibiting melanin formation in cut apples and potatoes."
        },
        {
            "question_text": "Which major milk protein precipitates when acid is added to lower milk pH to its isoelectric point of 4.6?",
            "option_a": "Lactalbumin",
            "option_b": "Casein",
            "option_c": "Globulin",
            "option_d": "Myoglobin",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Casein micelles lose electrostatic repulsion at pH 4.6 (isoelectric point), coagulating into curds for cheese and paneer."
        },
        {
            "question_text": "Which enzyme causes freshly sliced apples and potatoes to turn brown when exposed to oxygen?",
            "option_a": "Invertase Enzyme",
            "option_b": "Polyphenol Oxidase",
            "option_c": "Pectin Methylase",
            "option_d": "Beta-Galactosidase",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Polyphenol oxidase (PPO) oxidizes phenolic substrates in the presence of oxygen into o-quinones that polymerize to brown pigments."
        },
        {
            "question_text": "Which international food safety standard integrates ISO 9001 management principles with HACCP requirements?",
            "option_a": "ISO 14001",
            "option_b": "ISO 22000",
            "option_c": "ISO 27001",
            "option_d": "ISO 45001",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "ISO 22000 specifies requirements for a Food Safety Management System combining prerequisite programs and HACCP."
        },
        {
            "question_text": "What does 'UHT' stand for in commercial shelf-stable milk and juice processing?",
            "option_a": "Ultra High Temperature",
            "option_b": "Uniform Heat Treatment",
            "option_c": "Upper Heating Threshold",
            "option_d": "Ultra Homogenized Thermal",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "UHT (Ultra-High Temperature) sterilizes liquids at 135-150 degrees C for 2-5 seconds before aseptic packaging."
        },
        {
            "question_text": "Which gas is flushed into potato chip snack bags to displace oxygen and prevent lipid oxidation rancidity?",
            "option_a": "Nitrogen Gas",
            "option_b": "Propane Vapor",
            "option_c": "Ammonia Gas",
            "option_d": "Hydrogen Gas",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "Inert nitrogen flushing displaces oxygen to inhibit oxidative rancidity and cushions brittle snacks against crushing."
        },
        {
            "question_text": "Which polysaccharide extracted from citrus peels and apple pomace forms the gel structure in fruit jams and jellies?",
            "option_a": "Cellulose",
            "option_b": "Pectin",
            "option_c": "Chitin",
            "option_d": "Lignin",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "High-methoxyl pectin forms three-dimensional gel networks with sugar and acid at pH ~3.0-3.5 in jams and preserves."
        },

        # ==================== MEDIUM QUESTIONS (21-40) ====================
        {
            "question_text": "In thermal bacteriology, what does the 'D-value' (Decimal Reduction Time) represent?",
            "option_a": "Temperature increase needed to double sterilization rate",
            "option_b": "Time needed at a given temperature to kill 90% of spores",
            "option_c": "Minimum freezing duration to crystallize bound moisture",
            "option_d": "Total shelf life remaining after commercial cold storage",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "D-value is the heating time at a constant lethal temperature required to reduce a microbial population by 1 log (90%)."
        },
        {
            "question_text": "What does the 'Z-value' measure in thermal death time (TDT) calculations for food sterilization?",
            "option_a": "Moisture gain across multilayer polymer films per day",
            "option_b": "Temperature rise needed to reduce D-value by tenfold",
            "option_c": "Concentration of organic acid needed to lower pH by 1",
            "option_d": "Pressure gradient required across reverse osmosis filters",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "The Z-value represents the degrees Celsius (or F) change required to shift the D-value curve by one log cycle (10x)."
        },
        {
            "question_text": "Which sensory evaluation protocol presents two identical samples and one odd sample to test whether panelists perceive a difference?",
            "option_a": "Duo-Trio Matching Test",
            "option_b": "Triangle Discrimination Test",
            "option_c": "Nine-Point Hedonic Scale",
            "option_d": "Paired Preference Survey",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "A Triangle Test presents three coded samples (two identical, one different), requiring judges to identify the odd sample (chance = 1/3)."
        },
        {
            "question_text": "In Modified Atmosphere Packaging (MAP) of fresh respiring produce, what atmosphere adjustment typically slows respiration?",
            "option_a": "Increasing O2 above 40% and removing CO2",
            "option_b": "Reducing O2 levels and elevating CO2 levels",
            "option_c": "Pressurizing pouches using pure ozone vapor",
            "option_d": "Replacing headspace air with helium and neon",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Lowering oxygen (typically 2-5%) and raising carbon dioxide suppresses ethylene synthesis and aerobic respiration rate."
        },
        {
            "question_text": "What distinguishes 'Spray Drying' from drum drying in the production of instant milk and coffee powders?",
            "option_a": "Liquid feed is atomized as fine droplets into hot air",
            "option_b": "Product slurry freezes slowly on refrigerated rollers",
            "option_c": "Granules bake inside static conveyor convection ovens",
            "option_d": "Solids separate by high-speed vacuum centrifugation",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Spray drying atomizes liquid into tiny droplets within a hot air chamber, evaporating moisture within milliseconds."
        },
        {
            "question_text": "Which foodborne pathogen is uniquely concerning in ready-to-eat chilled foods because it can grow at refrigeration temperatures (2-4 C)?",
            "option_a": "Bacillus cereus",
            "option_b": "Listeria monocytogenes",
            "option_c": "Campylobacter jejuni",
            "option_d": "Vibrio cholerae",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Listeria monocytogenes is psychrotrophic and salt-tolerant, enabling proliferation in refrigerated deli meats and soft cheeses."
        },
        {
            "question_text": "What physicochemical phenomenon occurs in cooked starch gels upon cooling and storage, causing bread staling?",
            "option_a": "Gelatinization",
            "option_b": "Retrogradation",
            "option_c": "Caramelization",
            "option_d": "Dextrinization",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Starch retrogradation is the re-association and recrystallization of amylose and amylopectin chains during cooled storage."
        },
        {
            "question_text": "Which non-thermal preservation process subjects packaged foods to 400-600 MPa hydrostatic pressure to inactivate vegetative microbes?",
            "option_a": "Ohmic Heating",
            "option_b": "High Pressure Processing",
            "option_c": "Dielectric Radio Heating",
            "option_d": "Microwave Vacuum Puffing",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "High Pressure Processing (HPP / pascalization) disrupts microbial membranes cleanly without breaking covalent flavor bonds."
        },
        {
            "question_text": "In HACCP implementation, which step corresponds to Principle 1?",
            "option_a": "Establishing critical limits for each checkpoint",
            "option_b": "Conducting a systematic food hazard analysis",
            "option_c": "Setting corrective actions for process drift",
            "option_d": "Verifying system calibration and audit logs",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "HACCP Principle 1 requires identifying biological, chemical, and physical hazards likely to occur at each process step."
        },
        {
            "question_text": "What is the role of 'Hurdle Technology' in modern processed food formulation?",
            "option_a": "Relying on extreme autoclaving above 160 C alone",
            "option_b": "Combining mild barriers like aw, pH, and chill",
            "option_c": "Adding maximal synthetic preservatives to foods",
            "option_d": "Increasing packaging thickness to stop bruising",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Hurdle technology layers sub-lethal preservation factors (mild heat, reduced pH, lower aw, refrigeration) to preserve sensory quality."
        },
        {
            "question_text": "Which property of a polymer packaging film determines how rapidly atmospheric moisture enters dry crispy snacks?",
            "option_a": "Oxygen Transmission Rate (OTR)",
            "option_b": "Water Vapor Transmission Rate (WVTR)",
            "option_c": "Tensile Elongation Modulus (TEM)",
            "option_d": "Coefficient of Static Friction (COF)",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "WVTR quantifies the steady-state rate at which water vapor permeates through a barrier film under specific humidity gradients."
        },
        {
            "question_text": "During milk homogenization, what physical change prevents cream separation during refrigerated storage?",
            "option_a": "Casein micelles dissolve into clear whey fractions",
            "option_b": "Fat globules shear into uniform sub-micron droplets",
            "option_c": "Lactose crystallizes into insoluble milk powder",
            "option_d": "Calcium salts precipitate out as sediment layers",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "High-pressure homogenization reduces fat globule diameter below ~1 micron, drastically slowing Stokes' law creaming velocity."
        },
        {
            "question_text": "Which chemical spoilage pathway causes rancid off-odors in high-fat fried foods exposed to light and oxygen?",
            "option_a": "Hydrolytic Starch Cleavage",
            "option_b": "Free-Radical Lipid Autoxidation",
            "option_c": "Pectin Demethoxylation Cycle",
            "option_d": "Proteolytic Amino Decarboxylation",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Unsaturated fatty acids undergo initiation, propagation, and termination via peroxyl radicals, yielding volatile aldehydes/ketones."
        },
        {
            "question_text": "What unit operation uses high shear, pressure, and temperature inside a screw barrel to manufacture puffed breakfast cereals?",
            "option_a": "Freeze Concentration",
            "option_b": "Extrusion Cooking",
            "option_c": "Vacuum Evaporation",
            "option_d": "Centrifugal Separation",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "High-temperature short-time (HTST) extrusion cooks starch melts under pressure, flashing steam into expanded cellular puffs at the die."
        },
        {
            "question_text": "In food rheology, what flow behavior characterizes tomato ketchup that flows more easily when shaken or stirred?",
            "option_a": "Shear-Thickening (Dilatant)",
            "option_b": "Shear-Thinning (Pseudoplastic)",
            "option_c": "Ideal Newtonian Viscosity",
            "option_d": "Viscoelastic Solid Gel",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Pseudoplastic (shear-thinning) fluids exhibit decreasing apparent viscosity as shear rate increases."
        },
        {
            "question_text": "Which food additive acts as a humectant to retain softness and moisture in intermediate-moisture bakery products?",
            "option_a": "Glycerol",
            "option_b": "Sodium Nitrite",
            "option_c": "Calcium Silicate",
            "option_d": "Titanium Dioxide",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Glycerol and sorbitol bind free water molecules, lowering water activity while preserving soft, pliable textures."
        },
        {
            "question_text": "Which radiation source is internationally approved by Codex Alimentarius for sprout inhibition and microbial decontamination in spices?",
            "option_a": "Gamma Rays from Cobalt-60",
            "option_b": "Ultraviolet-A Blacklight",
            "option_c": "Infrared Ceramic Heaters",
            "option_d": "Low-Frequency Ultrasonic",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Gamma irradiation (Cobalt-60 / Cesium-137), electron beams, and X-rays break microbial DNA without inducing radioactivity."
        },
        {
            "question_text": "What distinguishes 'Reverse Osmosis' (RO) from 'Ultrafiltration' (UF) in dairy whey processing?",
            "option_a": "RO rejects small monovalent ions and passes only water",
            "option_b": "RO passes large whey proteins while holding sugars",
            "option_c": "UF operates above 150 bar osmotic pressure gradient",
            "option_d": "UF uses coarse woven mesh screens above 100 microns",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Reverse osmosis has the tightest membrane cutoff (~0.1 nm), retaining dissolved salts and lactose while permeating pure water."
        },
        {
            "question_text": "What is the main purpose of adding sodium nitrite during commercial meat curing?",
            "option_a": "Bleaching red myoglobin pigments to pale white",
            "option_b": "Inhibiting C. botulinum and fixing pink color",
            "option_c": "Increasing fat globule oxidation for flavor",
            "option_d": "Accelerating protein dehydration at freezing",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Nitrites form nitrosomyoglobin cured pigment and critically suppress Clostridium botulinum germination in cured meats."
        },
        {
            "question_text": "Which analytical technique measures total soluble solids (primarily sucrose percentage) in fruit juices using light refraction?",
            "option_a": "Brookfield Viscometry",
            "option_b": "Brix Refractometry",
            "option_c": "Hunter Colorimetry",
            "option_d": "Kjeldahl Titration",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "A refractometer measures refractive index calibrated in degrees Brix (1 degree Brix = 1 g sucrose per 100 g solution)."
        },

        # ==================== HARD QUESTIONS (41-50) ====================
        {
            "question_text": "In commercial canning of low-acid foods (pH > 4.6), what does the '12D Botulinum Cook' minimum process guarantee?",
            "option_a": "Twelve-minute hold at 100 C boiling water atmospheric pressure",
            "option_b": "Twelve-log reduction of Clostridium botulinum spores at 121 C",
            "option_c": "Twelve-month refrigerated shelf stability without preservatives",
            "option_d": "Twelve sequential washing stages before thermal retorting",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "With D121 of C. botulinum ~0.21 min, a 12D process (Fo >= 2.52-3.0 min) reduces probability of survival to 10^-12."
        },
        {
            "question_text": "Which chemical sterilant combined with UV or heat is standard for sterilizing aseptic laminated paperboard cartons prior to UHT filling?",
            "option_a": "Hydrogen Peroxide (30-35%)",
            "option_b": "Formaldehyde Vapor (5%)",
            "option_c": "Sodium Hypochlorite (1%)",
            "option_d": "Ethanol Solvent (70%)",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Food-grade 30-35% H2O2 combined with hot sterile air (~70-120 C) achieves rapid sporicidal surface sterilization leaving only H2O and O2."
        },
        {
            "question_text": "During air-blast dehydration of porous food solids, what governs moisture removal during the 'Constant Rate Period'?",
            "option_a": "Internal Fickian liquid diffusion through dried crusts",
            "option_b": "External convective heat and mass transfer at saturated air",
            "option_c": "Bound monolayer sorption isotherms along protein pores",
            "option_d": "Capillary pore collapse below the glass transition point",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "While surface remains saturated with free water, drying rate stays constant and is limited solely by air velocity, temperature, and humidity."
        },
        {
            "question_text": "Which lipid degradation index quantifies secondary oxidative breakdown products (principally malondialdehyde) in meat products?",
            "option_a": "Peroxide Value (PV Test)",
            "option_b": "TBARS Assay (MDA Index)",
            "option_c": "Iodine Absorption Value",
            "option_d": "Saponification Number",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "The Thiobarbituric Acid Reactive Substances (TBARS) assay measures malondialdehyde formed during decomposition of lipid hydroperoxides."
        },
        {
            "question_text": "What structural state transition explains why spray-dried fruit juice powders become sticky and cake rapidly above critical temperature/humidity?",
            "option_a": "Crossing above the Glass Transition Temperature (Tg)",
            "option_b": "Exceeding the Boiling Point Elevation Curve (Tb)",
            "option_c": "Reaching the Eutectic Freezing Equilibrium Point",
            "option_d": "Undergoing Complete Protein Thermal Denaturation",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Plasticization by moisture lowers Tg of amorphous sugars; above Tg, viscosity drops sharply causing inter-particle bridging and caking."
        },
        {
            "question_text": "Which antimicrobial bacteriocin produced by Lactococcus lactis is widely approved (E234) to prevent late blowing and spore outgrowth in processed cheese?",
            "option_a": "Natamycin",
            "option_b": "Nisin",
            "option_c": "Lysozyme",
            "option_d": "Pimaricin",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "Nisin is a 34-amino-acid lantibiotic peptide that forms pores in Gram-positive vegetative membranes and inhibits Clostridium spores."
        },
        {
            "question_text": "In Continuous Aseptic Tube-in-Tube Thermal Processing of viscous purees, why must residence time calculation account for laminar flow?",
            "option_a": "Centerline fluid moves twice as fast as mean velocity",
            "option_b": "Wall fluid moves faster due to boundary slip layers",
            "option_c": "Turbulent eddies flatten temperature gradients evenly",
            "option_d": "Viscosity drops to zero inside polished steel pipes",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "In parabolic Newtonian laminar flow, Vmax = 2 * Vavg at the centerline; sterility hold tubes must be sized for the fastest-moving particle."
        },
        {
            "question_text": "Which rapid test uses a synthetic substrate (p-nitrophenyl phosphate) or fluorometric assay to detect residual active Alkaline Phosphatase in milk?",
            "option_a": "Fluorophos / Scharer Test",
            "option_b": "Resazurin Reduction Dye Test",
            "option_c": "Gerber Butyrometer Method",
            "option_d": "Mojonnier Ether Extraction",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Scharer colorimetric and Fluorophos fluorometric assays detect down to <0.1% raw milk contamination via alkaline phosphatase cleavage."
        },
        {
            "question_text": "Which packaging structure prevents 'scalping' of citrus limonene aroma compounds in aseptically filled orange juice cartons?",
            "option_a": "Uncoated Low-Density Polyethylene",
            "option_b": "EVOH / Foil High-Barrier Liner",
            "option_c": "Perforated Polypropylene Mesh",
            "option_d": "Waxed Kraft Cellulose Paper",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "LDPE absorbs lipophilic terpene flavor compounds (scalping), whereas EVOH or aluminum foil barriers minimize aroma absorption and O2 ingress."
        },
        {
            "question_text": "In the BET / GAB moisture sorption isotherm models, what critical moisture level corresponds to maximum shelf stability of dehydrated foods?",
            "option_a": "BET Monolayer Moisture (m0)",
            "option_b": "Capillary Condensation Zone",
            "option_c": "Saturation Deliquescence Point",
            "option_d": "Critical Aw = 0.85 Threshold",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "At BET monolayer moisture (typically aw ~0.2-0.3), polar sites are shielded against oxidation while free water remains unavailable for reactions."
        }
    ]
