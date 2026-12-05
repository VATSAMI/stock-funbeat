#!/usr/bin/env python3
from __future__ import annotations
"""
Stock FunBeat — Objective Fundamental & Financial Heartbeat Calculator
Educational & Quantitative Financial Screening Engine (SEBI-Compliant Calculator)
"""

import math
from datetime import datetime

try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False


DISCLAIMER_TEXT = (
    "Educational & Quantitative Calculator Only: Stock FunBeat summarizes historical public financial "
    "data and performs rule-based mathematical sensitivity calculations. It is NOT a SEBI-registered "
    "Investment Adviser or Research Analyst. No output herein constitutes investment advice, a price "
    "target, or a recommendation to buy, sell, or hold any security."
)

SECTOR_FUNDAMENTALS = {
    "Banking & Financials": {
        "description": "Traditional metrics like Debt-to-Equity, EBITDA, and Free Cash Flow do not apply because money itself is the raw material (includes Banks, NBFCs, MFIs, and Capital Market plays).",
        "valuation_anchor": "Price-to-Book (P/B) paired with Return on Assets (RoA) [Banks: RoA > 1.5%; NBFCs/MFIs: RoA > 2.5%-3.5%]",
        "metrics": [
            ("Net Interest Margin (NIM)", "Spread between interest earned on loans and interest paid on deposits/borrowings. Analysts look for stable or expanding NIMs."),
            ("Asset Quality (GNPA & NNPA)", "Gross and Net Non-Performing Assets measure bad loans. Crucial for mid/small-cap NBFCs and microfinance lenders."),
            ("Provision Coverage Ratio (PCR)", "Buffer against defaults. Benchmark threshold is typically above 70%."),
            ("CASA Ratio / Cost of Funds", "Higher CASA (for banks) or lower borrowing cost (for NBFCs) indicates a structural funding advantage."),
            ("Capital Adequacy Ratio (CAR / CRAR)", "Measures financial stability and capacity to absorb losses while continuing to lend."),
        ],
    },
    "Information Technology & ER&D": {
        "description": "Asset-light IT services, ER&D (engineering R&D), and product/SaaS firms where human capital, client stickiness, and deal ramp-ups drive margins.",
        "valuation_anchor": "P/E Ratio & EV/EBIT backed by Free Cash Flow Yield",
        "metrics": [
            ("Constant Currency (CC) Revenue Growth", "Strips out USD/INR currency swings to reveal underlying organic demand."),
            ("Deal Wins / Total Contract Value (TCV)", "Forward-looking indicator of 12-24 month revenue visibility—critical for mid-cap IT challengers."),
            ("EBIT Margin & Utilization Rate", "Operating margins reflect pricing power; employee utilization (ex-trainees) shows bench efficiency."),
            ("Attrition & Top-Client Concentration", "High reliance on top 5 clients represents concentration risk in mid/small-cap IT firms."),
            ("Cash Conversion (OCF / EBITDA)", "Operating Cash Flow to EBITDA benchmark typically exceeds 80%-85%."),
        ],
    },
    "FMCG & Consumer Staples": {
        "description": "Mature, brand-driven businesses with predictable cash flows and high working capital efficiency.",
        "valuation_anchor": "ROCE (often 30%+) and EV/EBITDA",
        "metrics": [
            ("Volume Growth vs. Value Growth", "Sustainable top-line expansion relies on unit volume growth (rural vs. urban), not just price hikes."),
            ("Gross Margins", "Tracks raw material inflation (palm oil, crude derivatives, agri-commodities) and pricing power."),
            ("Advertising & Promotion (A&P) Spend", "Sustained brand investment supports market share; abrupt cuts to boost short-term profit warrant scrutiny."),
            ("Cash Conversion Cycle (CCC)", "Leading operators often run a negative working capital cycle—collecting cash before paying suppliers."),
        ],
    },
    "Consumer Discretionary, Retail & QSR": {
        "description": "Fast-growing mid/small-cap consumer plays (apparel retail, footwear, QSR, luggage, durables) driven by store expansion and discretionary spending.",
        "valuation_anchor": "EV/EBITDA (Pre-IndAS 116) & P/E relative to Store Expansion / SSSG",
        "metrics": [
            ("Same-Store Sales Growth (SSSG)", "Measures organic revenue growth from existing stores open > 1 year—separates organic demand from new-store additions."),
            ("Store Rollout Pace & Payback Period", "Healthy retail/QSR unit economics typically recover store capex within 2.5-3.5 years."),
            ("Pre-IndAS EBITDA Margin", "Adjusts for lease accounting distortions to reflect store-level cash profitability."),
            ("Inventory Days & Working Capital", "Elevated inventory in fashion/durables can lead to end-of-season discounting and margin compression."),
        ],
    },
    "Pharmaceuticals, APIs & Healthcare": {
        "description": "R&D-intensive formulations, API/CDMO manufacturers, and hospital/diagnostic chains governed by regulatory audits and capacity utilization.",
        "valuation_anchor": "EV/EBITDA and Core P/E (adjusted for R&D/one-offs)",
        "metrics": [
            ("R&D Spend (% of Sales) [Pharma/CDMO]", "Typically 6%-10% for complex generics/specialty players; supports future molecule pipeline."),
            ("Regulatory Track Record [Pharma/API]", "History of USFDA / EMA plant inspections (clean audits vs. Form 483 / OAI observations)."),
            ("Geography & Therapy Mix", "Domestic branded formulations offer steady cash flows; US generics/APIs face cyclical price erosion."),
            ("ARPOB & Occupancy [Hospitals]", "Average Revenue Per Occupied Bed (ARPOB) and 65%-75% occupancy drive hospital operating leverage."),
        ],
    },
    "Automobiles & Auto Ancillaries": {
        "description": "OEMs and mid/small-cap component makers transitioning toward EVs, premiumization, and global export supply chains.",
        "valuation_anchor": "P/E on normalized mid-cycle earnings & EV/EBITDA",
        "metrics": [
            ("Segment Volume & Content per Vehicle", "For OEMs track monthly dispatches; for ancillaries track rising value/content supplied per vehicle."),
            ("EBITDA Margin & Raw Material Pass-Through", "Ability to pass on steel, aluminum, and rubber price swings with a 1-quarter lag."),
            ("EV / Powertrain Agnostic Mix", "Indicates how insulated component makers are from ICE powertrain transition risk."),
            ("Order Book & Export Diversification", "Multi-year global OEM orders reduce dependence on domestic auto cycles."),
        ],
    },
    "Capital Goods, Engineering & Infrastructure": {
        "description": "Order-book-driven businesses (transformers, turbines, EPC, roads, water) sensitive to capex cycles and working capital discipline.",
        "valuation_anchor": "P/E relative to Order Book visibility & ROCE",
        "metrics": [
            ("Order Book-to-Bill Ratio", "Unexecuted order book divided by trailing 12-month revenue. 2x-3x indicates multi-year visibility."),
            ("Order Inflow Growth", "New orders won during the quarter—a leading indicator of future revenue execution."),
            ("Working Capital & Receivable Days", "Delayed payments from government/PSU clients can lock up cash in small-cap EPC firms."),
            ("Debt-to-Equity & Interest Coverage", "High leverage during a capex slowdown significantly increases balance-sheet stress."),
        ],
    },
    "Specialty Chemicals & Agrochemicals": {
        "description": "Dominated by Indian mid-caps and small-caps (fluorochemicals, amines, custom synthesis, crop protection) sensitive to China+1 and global inventory cycles.",
        "valuation_anchor": "EV/EBITDA & P/E on normalized capacity utilization",
        "metrics": [
            ("Gross Margin & Spread Stability", "Measures pricing power and resilience against raw material or global dumping volatility."),
            ("Asset Turnover & CWIP Conversion", "Tracks how quickly Capital Work-in-Progress (new plants) converts into revenue."),
            ("Customer Stickiness & Custom Synthesis Mix", "Long-term contract manufacturing (CSM) typically exhibits higher stability than commodity intermediates."),
            ("Working Capital Cycle (Inventory + Debtors)", "Agrochemical and specialty players often experience seasonal working capital swings."),
        ],
    },
    "Metals, Mining & Commodities": {
        "description": "Cyclical commodities where earnings fluctuate with global prices; low trailing P/E ratios frequently coincide with peak cycle earnings.",
        "valuation_anchor": "EV/EBITDA and Price-to-Book (P/B) rather than trailing P/E",
        "metrics": [
            ("Cost of Production (Backward Integration)", "Captive iron ore, coal mines, or power plants cushion margins during downcycles."),
            ("Spread / Realization per Ton", "Difference between finished product prices and key input costs (e.g., steel vs. coking coal/ore)."),
            ("Capacity Utilization & Capex Timing", "Commissioning new capacity ahead of an upcycle drives operating leverage."),
            ("Net Debt-to-EBITDA", "Keeping Net Debt/EBITDA below 1.5x-2x provides balance-sheet resilience through cyclical troughs."),
        ],
    },
    "Power, Utilities & Telecom": {
        "description": "Heavy upfront infrastructure capex with regulated or subscription-based recurring cash flows.",
        "valuation_anchor": "EV/EBITDA, Dividend Yield, and Price-to-Book (Regulated Equity)",
        "metrics": [
            ("Plant Load Factor (PLF) [Power]", "Measures capacity utilization of power generation plants."),
            ("PPA Coverage [Power]", "Long-term Power Purchase Agreements with fuel pass-through clauses shield against input spikes."),
            ("Receivable Days from DISCOMs [Power]", "Key indicator for assessing working capital and cash collection delays."),
            ("ARPU & Churn [Telecom]", "Average Revenue Per User drives operating leverage; low churn and 4G/5G upgrades show retention."),
        ],
    },
    "Real Estate & Building Materials": {
        "description": "Developers plus mid/small-cap building material plays (PVC pipes, tiles, sanitaryware, wires & cables, plywood) linked to housing cycles.",
        "valuation_anchor": "EV / Embedded EBITDA of Pre-Sales (Developers) | P/E & ROCE (Building Materials)",
        "metrics": [
            ("Pre-Sales & Collections [Real Estate]", "Operational indicators of demand and cash inflow, often more informative than accounting P&L revenue."),
            ("Volume Growth & Dealer Network [Bldg Mat]", "Tonnage/volume growth in pipes, cables, and tiles separates real demand from polymer/copper price pass-through."),
            ("Working Capital Days & Net Debt", "High leverage paired with slow collections is a key risk factor for developers."),
            ("ROCE (> 18%-20% for Bldg Materials)", "Distinguishes capital-efficient branded compounders from capital-heavy operators."),
        ],
    },
    "Logistics, Ports & Railways": {
        "description": "Asset-heavy or asset-light supply chain plays (container rail, ports, 3PL, express cargo, railway rolling stock) tied to EXIM trade and GDP.",
        "valuation_anchor": "EV/EBITDA & P/E relative to Volume / Order Growth",
        "metrics": [
            ("Volume Growth (TEUs / Tonnage / Parcels)", "Container or freight volume growth tracks physical market share expansion."),
            ("EBITDA per Ton / TEU & Fleet Utilization", "Measures operating leverage and pricing discipline in competitive freight markets."),
            ("Asset-Light vs. Asset-Heavy ROCE", "3PL/express players rely on high asset turns; ports/rail operators rely on long concession periods."),
            ("Receivable Days (B2B / Govt Clients)", "Working capital discipline is essential for mid/small-cap logistics operators."),
        ],
    },
    "Textiles, Apparels & EMS / Defence": {
        "description": "Export-oriented garment/home-textile manufacturers and high-growth Electronics Manufacturing Services (EMS) & Defence mid/small-caps.",
        "valuation_anchor": "P/E, EV/EBITDA & Order Book / Asset Turnover",
        "metrics": [
            ("Order Book & Customer Concentration", "High reliance on 1-2 global retailers (textiles) or single OEMs (EMS) increases revenue concentration risk."),
            ("Asset Turnover (Revenue / Fixed Assets)", "EMS and textile businesses require high asset turns (3x-5x+ for EMS) to generate strong ROCE."),
            ("EBITDA Margin & Value-Addition", "Shifting from yarn/fabric to garments (Textiles) or box-build/ODM (EMS) structurally lifts margins."),
            ("Working Capital & Inventory Days", "Import lead times for electronic components or cotton cycles can stretch cash conversion."),
        ],
    },
}

UNIVERSAL_RED_FLAGS = [
    ("CFO vs. PAT", "Cumulative Operating Cash Flow over 3-5 years should broadly align with cumulative Net Profit."),
    ("Promoter Pledging & RPTs", "Elevated share pledging or complex related-party transactions warrant deeper governance review."),
    ("ROCE vs. Cost of Capital", "Economic value creation occurs when ROCE consistently exceeds WACC (typically 11%-13% in India)."),
]

KNOWN_STOCKS = {
    "HDFCBANK": ("HDFC Bank Ltd.", "Banking & Financials"),
    "ICICIBANK": ("ICICI Bank Ltd.", "Banking & Financials"),
    "SBIN": ("State Bank of India", "Banking & Financials"),
    "KOTAKBANK": ("Kotak Mahindra Bank Ltd.", "Banking & Financials"),
    "AXISBANK": ("Axis Bank Ltd.", "Banking & Financials"),
    "BAJFINANCE": ("Bajaj Finance Ltd.", "Banking & Financials"),
    "FEDERALBNK": ("The Federal Bank Ltd.", "Banking & Financials"),
    "IDFCFIRSTB": ("IDFC First Bank Ltd.", "Banking & Financials"),
    "KARURVYSYA": ("Karur Vysya Bank Ltd.", "Banking & Financials"),
    "CUB": ("City Union Bank Ltd.", "Banking & Financials"),
    "CHOLAFIN": ("Cholamandalam Investment & Finance", "Banking & Financials"),
    "MUTHOOTFIN": ("Muthoot Finance Ltd.", "Banking & Financials"),
    "MANAPPURAM": ("Manappuram Finance Ltd.", "Banking & Financials"),
    "CREDITACC": ("CreditAccess Grameen Ltd.", "Banking & Financials"),
    "CDSL": ("Central Depository Services (India) Ltd.", "Banking & Financials"),
    "MCX": ("Multi Commodity Exchange of India Ltd.", "Banking & Financials"),
    "ANGELONE": ("Angel One Ltd.", "Banking & Financials"),
    "360ONE": ("360 ONE WAM Ltd.", "Banking & Financials"),
    "JPM": ("JPMorgan Chase & Co.", "Banking & Financials"),
    "TCS": ("Tata Consultancy Services Ltd.", "Information Technology & ER&D"),
    "INFY": ("Infosys Ltd.", "Information Technology & ER&D"),
    "WIPRO": ("Wipro Ltd.", "Information Technology & ER&D"),
    "HCLTECH": ("HCL Technologies Ltd.", "Information Technology & ER&D"),
    "TECHM": ("Tech Mahindra Ltd.", "Information Technology & ER&D"),
    "LTIM": ("LTIMindtree Ltd.", "Information Technology & ER&D"),
    "PERSISTENT": ("Persistent Systems Ltd.", "Information Technology & ER&D"),
    "COFORGE": ("Coforge Ltd.", "Information Technology & ER&D"),
    "KPITTECH": ("KPIT Technologies Ltd.", "Information Technology & ER&D"),
    "TATAELXSI": ("Tata Elxsi Ltd.", "Information Technology & ER&D"),
    "CYIENT": ("Cyient Ltd.", "Information Technology & ER&D"),
    "BSOFT": ("Birlasoft Ltd.", "Information Technology & ER&D"),
    "ZENSARTECH": ("Zensar Technologies Ltd.", "Information Technology & ER&D"),
    "HAPPSTMNDS": ("Happiest Minds Technologies Ltd.", "Information Technology & ER&D"),
    "MSFT": ("Microsoft Corporation", "Information Technology & ER&D"),
    "AAPL": ("Apple Inc.", "Information Technology & ER&D"),
    "ITC": ("ITC Ltd.", "FMCG & Consumer Staples"),
    "HINDUNILVR": ("Hindustan Unilever Ltd.", "FMCG & Consumer Staples"),
    "NESTLEIND": ("Nestle India Ltd.", "FMCG & Consumer Staples"),
    "BRITANNIA": ("Britannia Industries Ltd.", "FMCG & Consumer Staples"),
    "TATACONSUM": ("Tata Consumer Products Ltd.", "FMCG & Consumer Staples"),
    "VARUNBEV": ("Varun Beverages Ltd.", "FMCG & Consumer Staples"),
    "VBL": ("Varun Beverages Ltd.", "FMCG & Consumer Staples"),
    "MARICO": ("Marico Ltd.", "FMCG & Consumer Staples"),
    "DABUR": ("Dabur India Ltd.", "FMCG & Consumer Staples"),
    "EMAMILTD": ("Emami Ltd.", "FMCG & Consumer Staples"),
    "JYOTHYLAB": ("Jyothy Labs Ltd.", "FMCG & Consumer Staples"),
    "BIKAJI": ("Bikaji Foods International Ltd.", "FMCG & Consumer Staples"),
    "TRENT": ("Trent Ltd.", "Consumer Discretionary, Retail & QSR"),
    "TITAN": ("Titan Company Ltd.", "Consumer Discretionary, Retail & QSR"),
    "DMART": ("Avenue Supermarts Ltd. (DMart)", "Consumer Discretionary, Retail & QSR"),
    "JUBLFOOD": ("Jubilant FoodWorks Ltd.", "Consumer Discretionary, Retail & QSR"),
    "DEVYANI": ("Devyani International Ltd.", "Consumer Discretionary, Retail & QSR"),
    "WESTLIFE": ("Westlife Foodworld Ltd.", "Consumer Discretionary, Retail & QSR"),
    "PAGEIND": ("Page Industries Ltd.", "Consumer Discretionary, Retail & QSR"),
    "MANYAVAR": ("Vedant Fashions Ltd.", "Consumer Discretionary, Retail & QSR"),
    "METROBRAND": ("Metro Brands Ltd.", "Consumer Discretionary, Retail & QSR"),
    "BATAINDIA": ("Bata India Ltd.", "Consumer Discretionary, Retail & QSR"),
    "SAFARI": ("Safari Industries (India) Ltd.", "Consumer Discretionary, Retail & QSR"),
    "VIPIND": ("VIP Industries Ltd.", "Consumer Discretionary, Retail & QSR"),
    "VOLTAS": ("Voltas Ltd.", "Consumer Discretionary, Retail & QSR"),
    "BLUESTARCO": ("Blue Star Ltd.", "Consumer Discretionary, Retail & QSR"),
    "CROMPTON": ("Crompton Greaves Consumer Electricals", "Consumer Discretionary, Retail & QSR"),
    "SUNPHARMA": ("Sun Pharmaceutical Industries Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "CIPLA": ("Cipla Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "DRREDDY": ("Dr. Reddy's Laboratories Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "DIVISLAB": ("Divi's Laboratories Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "LAURUSLABS": ("Laurus Labs Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "GRANULES": ("Granules India Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "AJANTPHARM": ("Ajanta Pharma Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "JBCHEPHARM": ("J.B. Chemicals & Pharmaceuticals Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "SUVENPHAR": ("Cohance Lifesciences / Suven Pharma", "Pharmaceuticals, APIs & Healthcare"),
    "APOLLOHOSP": ("Apollo Hospitals Enterprise Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "MAXHEALTH": ("Max Healthcare Institute Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "KIMS": ("Krishna Institute of Medical Sciences", "Pharmaceuticals, APIs & Healthcare"),
    "LALPATHLAB": ("Dr. Lal PathLabs Ltd.", "Pharmaceuticals, APIs & Healthcare"),
    "MARUTI": ("Maruti Suzuki India Ltd.", "Automobiles & Auto Ancillaries"),
    "TATAMOTORS": ("Tata Motors Ltd.", "Automobiles & Auto Ancillaries"),
    "M&M": ("Mahindra & Mahindra Ltd.", "Automobiles & Auto Ancillaries"),
    "BAJAJ-AUTO": ("Bajaj Auto Ltd.", "Automobiles & Auto Ancillaries"),
    "EICHERMOT": ("Eicher Motors Ltd.", "Automobiles & Auto Ancillaries"),
    "MOTHERSON": ("Samvardhana Motherson International", "Automobiles & Auto Ancillaries"),
    "SONACOMS": ("Sona BLW Precision Forgings Ltd.", "Automobiles & Auto Ancillaries"),
    "ENDURANCE": ("Endurance Technologies Ltd.", "Automobiles & Auto Ancillaries"),
    "UNO": ("UNO Minda Ltd.", "Automobiles & Auto Ancillaries"),
    "UNOMINDA": ("UNO Minda Ltd.", "Automobiles & Auto Ancillaries"),
    "CRAFTSMAN": ("Craftsman Automation Ltd.", "Automobiles & Auto Ancillaries"),
    "GABRIEL": ("Gabriel India Ltd.", "Automobiles & Auto Ancillaries"),
    "LT": ("Larsen & Toubro Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "SIEMENS": ("Siemens Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "ABB": ("ABB India Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "CUMMINSIND": ("Cummins India Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "THERMAX": ("Thermax Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "TRITURBINE": ("Triveni Turbine Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "KEC": ("KEC International Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "KALPATPOWR": ("Kalpataru Projects International Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "PNCINFRA": ("PNC Infratech Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "KNRCON": ("KNR Constructions Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "CGPOWER": ("CG Power and Industrial Solutions", "Capital Goods, Engineering & Infrastructure"),
    "APARINDS": ("Apar Industries Ltd.", "Capital Goods, Engineering & Infrastructure"),
    "PIDILITIND": ("Pidilite Industries Ltd.", "Specialty Chemicals & Agrochemicals"),
    "SRF": ("SRF Ltd.", "Specialty Chemicals & Agrochemicals"),
    "DEEPAKNTR": ("Deepak Nitrite Ltd.", "Specialty Chemicals & Agrochemicals"),
    "NAVINFLUOR": ("Navin Fluorine International Ltd.", "Specialty Chemicals & Agrochemicals"),
    "ATUL": ("Atul Ltd.", "Specialty Chemicals & Agrochemicals"),
    "AARTIIND": ("Aarti Industries Ltd.", "Specialty Chemicals & Agrochemicals"),
    "ALKYLAMINE": ("Alkyl Amines Chemicals Ltd.", "Specialty Chemicals & Agrochemicals"),
    "BALAMINES": ("Balaji Amines Ltd.", "Specialty Chemicals & Agrochemicals"),
    "CLEAN": ("Clean Science and Technology Ltd.", "Specialty Chemicals & Agrochemicals"),
    "FINEORG": ("Fine Organic Industries Ltd.", "Specialty Chemicals & Agrochemicals"),
    "PIIND": ("PI Industries Ltd.", "Specialty Chemicals & Agrochemicals"),
    "UPL": ("UPL Ltd.", "Specialty Chemicals & Agrochemicals"),
    "SUMICHEM": ("Sumitomo Chemical India Ltd.", "Specialty Chemicals & Agrochemicals"),
    "TATASTEEL": ("Tata Steel Ltd.", "Metals, Mining & Commodities"),
    "JSWSTEEL": ("JSW Steel Ltd.", "Metals, Mining & Commodities"),
    "HINDALCO": ("Hindalco Industries Ltd.", "Metals, Mining & Commodities"),
    "COALINDIA": ("Coal India Ltd.", "Metals, Mining & Commodities"),
    "JINDALSTEL": ("Jindal Steel & Power Ltd.", "Metals, Mining & Commodities"),
    "APLAPOLLO": ("APL Apollo Tubes Ltd.", "Metals, Mining & Commodities"),
    "RATNAMANI": ("Ratnamani Metals & Tubes Ltd.", "Metals, Mining & Commodities"),
    "WELCORP": ("Welspun Corp Ltd.", "Metals, Mining & Commodities"),
    "NTPC": ("NTPC Ltd.", "Power, Utilities & Telecom"),
    "POWERGRID": ("Power Grid Corporation of India", "Power, Utilities & Telecom"),
    "TATAPOWER": ("Tata Power Company Ltd.", "Power, Utilities & Telecom"),
    "BHARTIARTL": ("Bharti Airtel Ltd.", "Power, Utilities & Telecom"),
    "IEX": ("Indian Energy Exchange Ltd.", "Power, Utilities & Telecom"),
    "NHPC": ("NHPC Ltd.", "Power, Utilities & Telecom"),
    "DLF": ("DLF Ltd.", "Real Estate & Building Materials"),
    "LODHA": ("Macrotech Developers Ltd. (Lodha)", "Real Estate & Building Materials"),
    "GODREJPROP": ("Godrej Properties Ltd.", "Real Estate & Building Materials"),
    "OBEROIRLTY": ("Oberoi Realty Ltd.", "Real Estate & Building Materials"),
    "PRESTIGE": ("Prestige Estates Projects Ltd.", "Real Estate & Building Materials"),
    "ASTRAL": ("Astral Ltd.", "Real Estate & Building Materials"),
    "SUPREMEIND": ("Supreme Industries Ltd.", "Real Estate & Building Materials"),
    "FINPIPE": ("Finolex Industries Ltd.", "Real Estate & Building Materials"),
    "POLYCAB": ("Polycab India Ltd.", "Real Estate & Building Materials"),
    "KEI": ("KEI Industries Ltd.", "Real Estate & Building Materials"),
    "KAJARIACER": ("Kajaria Ceramics Ltd.", "Real Estate & Building Materials"),
    "CERA": ("Cera Sanitaryware Ltd.", "Real Estate & Building Materials"),
    "CENTURYPLY": ("Century Plyboards (India) Ltd.", "Real Estate & Building Materials"),
    "ADANIPORTS": ("Adani Ports and Special Economic Zone", "Logistics, Ports & Railways"),
    "CONCOR": ("Container Corporation of India Ltd.", "Logistics, Ports & Railways"),
    "DELHIVERY": ("Delhivery Ltd.", "Logistics, Ports & Railways"),
    "BLUEDART": ("Blue Dart Express Ltd.", "Logistics, Ports & Railways"),
    "TCI": ("Transport Corporation of India Ltd.", "Logistics, Ports & Railways"),
    "MAHLOG": ("Mahindra Logistics Ltd.", "Logistics, Ports & Railways"),
    "IRCTC": ("Indian Railway Catering & Tourism Corp", "Logistics, Ports & Railways"),
    "RVNL": ("Rail Vikas Nigam Ltd.", "Logistics, Ports & Railways"),
    "TITAGARH": ("Titagarh Rail Systems Ltd.", "Logistics, Ports & Railways"),
    "KPRMILL": ("K.P.R. Mill Ltd.", "Textiles, Apparels & EMS / Defence"),
    "GOKEX": ("Gokaldas Exports Ltd.", "Textiles, Apparels & EMS / Defence"),
    "RAYMOND": ("Raymond Ltd.", "Textiles, Apparels & EMS / Defence"),
    "WELSPUNLIV": ("Welspun Living Ltd.", "Textiles, Apparels & EMS / Defence"),
    "DIXON": ("Dixon Technologies (India) Ltd.", "Textiles, Apparels & EMS / Defence"),
    "AMBER": ("Amber Enterprises India Ltd.", "Textiles, Apparels & EMS / Defence"),
    "KAYNES": ("Kaynes Technology India Ltd.", "Textiles, Apparels & EMS / Defence"),
    "SYRMA": ("Syrma SGS Technology Ltd.", "Textiles, Apparels & EMS / Defence"),
    "DATAPATTNS": ("Data Patterns (India) Ltd.", "Textiles, Apparels & EMS / Defence"),
    "HAL": ("Hindustan Aeronautics Ltd.", "Textiles, Apparels & EMS / Defence"),
    "BEL": ("Bharat Electronics Ltd.", "Textiles, Apparels & EMS / Defence"),
    "MAZDOCK": ("Mazagon Dock Shipbuilders Ltd.", "Textiles, Apparels & EMS / Defence"),
    "COCHINSHIP": ("Cochin Shipyard Ltd.", "Textiles, Apparels & EMS / Defence"),
}


def classify_market_cap(mcap_raw, currency: str = "INR"):
    if not isinstance(mcap_raw, (int, float)) or mcap_raw <= 0:
        return "Market Cap: N/A", ""

    if currency == "INR":
        mcap_cr = mcap_raw / 1e7
        if mcap_cr >= 20000:
            tier = f"Large-Cap (₹{mcap_cr:,.0f} Cr)"
            note = "Lower liquidity risk & broader institutional coverage; key analytical focus is valuation multiples vs. earnings growth."
        elif mcap_cr >= 5000:
            tier = f"Mid-Cap (₹{mcap_cr:,.0f} Cr)"
            note = "Growth-phase cohort—analytical focus is ROCE expansion, market-share gains, and valuation discipline."
        elif mcap_cr >= 500:
            tier = f"Small-Cap (₹{mcap_cr:,.0f} Cr)"
            note = "Higher volatility & execution sensitivity—analytical focus is CFO/PAT cash conversion, working capital days, and governance."
        else:
            tier = f"Micro-Cap (₹{mcap_cr:,.0f} Cr)"
            note = "Elevated business & liquidity sensitivity—analytical focus is low leverage and clean operating cash flows."
        return tier, note
    else:
        mcap_b = mcap_raw / 1e9
        if mcap_b >= 10:
            tier = f"Large-Cap (${mcap_b:,.1f}B)"
            note = "Established scale; key analytical focus is valuation multiples and free cash flow yield."
        elif mcap_b >= 2:
            tier = f"Mid-Cap (${mcap_b:,.1f}B)"
            note = "Growth phase; analytical focus is margin durability and balance-sheet strength."
        else:
            tier = f"Small-Cap (${mcap_b:,.2f}B)"
            note = "Higher volatility; analytical focus is positive operating cash flow and low leverage."
        return tier, note


def map_yf_sector_to_category(yf_sector: str, yf_industry: str) -> str:
    s = (yf_sector or "").lower()
    ind = (yf_industry or "").lower()

    if "financial" in s or any(k in ind for k in ["bank", "insurance", "credit", "capital markets", "asset management"]):
        return "Banking & Financials"
    if "technology" in s or any(k in ind for k in ["software", "it services", "semiconductor", "information technology"]):
        return "Information Technology & ER&D"
    if any(k in ind for k in ["electronic components", "contract manufacturing", "aerospace", "defense", "textile", "apparel"]):
        return "Textiles, Apparels & EMS / Defence"
    if "consumer defensive" in s or "consumer staples" in s or any(k in ind for k in ["packaged foods", "beverages", "household", "personal products"]):
        return "FMCG & Consumer Staples"
    if "consumer cyclical" in s or any(k in ind for k in ["retail", "restaurant", "footwear", "furnishings", "leisure", "appliances"]):
        return "Consumer Discretionary, Retail & QSR"
    if "healthcare" in s or any(k in ind for k in ["drug", "pharma", "hospital", "medical", "biotech", "diagnostics"]):
        return "Pharmaceuticals, APIs & Healthcare"
    if any(k in ind for k in ["auto", "vehicle", "tire", "motor"]):
        return "Automobiles & Auto Ancillaries"
    if any(k in ind for k in ["specialty chemicals", "agricultural inputs", "chemicals"]):
        return "Specialty Chemicals & Agrochemicals"
    if any(k in ind for k in ["railroad", "marine", "shipping", "trucking", "integrated freight", "logistics", "airports"]):
        return "Logistics, Ports & Railways"
    if "real estate" in s or any(k in ind for k in ["building products", "building materials", "lumber", "plastic"]):
        return "Real Estate & Building Materials"
    if "industrials" in s or any(k in ind for k in ["engineering", "construction", "machinery", "electrical equipment"]):
        return "Capital Goods, Engineering & Infrastructure"
    if "basic materials" in s or any(k in ind for k in ["steel", "aluminum", "mining", "metals", "coal"]):
        return "Metals, Mining & Commodities"
    if "utilities" in s or "communication" in s or any(k in ind for k in ["telecom", "power", "electric"]):
        return "Power, Utilities & Telecom"
    return ""


def _get_row_series(df, candidate_names, tail_n: int = 3):
    if df is None or df.empty:
        return None
    for name in candidate_names:
        if name in df.index:
            s = df.loc[name].dropna()
            if not s.empty:
                s = s.sort_index()
                return s.tail(tail_n)
    return None


def _format_quarter_label(idx) -> str:
    if hasattr(idx, "strftime"):
        return idx.strftime("%b '%y")
    return str(idx)[:10]


def _next_quarter_labels(last_idx, count: int = 4) -> list[str]:
    labels = []
    if hasattr(last_idx, "year") and hasattr(last_idx, "month"):
        y, m = int(last_idx.year), int(last_idx.month)
        month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                       "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        for step in range(1, count + 1):
            m += 3
            while m > 12:
                m -= 12
                y += 1
            labels.append(f"Q+{step} ({month_names[m - 1]} '{str(y)[-2:]})")
    else:
        for step in range(1, count + 1):
            labels.append(f"Q+{step} (+{step*3}M)")
    return labels


def _calc_cagr(series):
    if series is None or len(series) < 2:
        return None
    start_val = float(series.iloc[0])
    end_val = float(series.iloc[-1])
    periods = len(series) - 1
    if start_val <= 0 or end_val <= 0:
        return None
    return ((end_val / start_val) ** (1.0 / periods) - 1.0) * 100.0


def fetch_yfinance_3yr(ticker: str):
    if not HAS_YFINANCE:
        return None

    for suffix in (".NS", ".BO", ""):
        try:
            t = yf.Ticker(ticker + suffix)
            info = t.info or {}
            if not info.get("longName") and not info.get("shortName"):
                continue

            mapped = map_yf_sector_to_category(info.get("sector", ""), info.get("industry", ""))

            fin = getattr(t, "financials", None)
            bs = getattr(t, "balance_sheet", None)
            cf = getattr(t, "cashflow", None)
            qfin = getattr(t, "quarterly_financials", None)
            if qfin is None or (hasattr(qfin, "empty") and qfin.empty):
                qfin = getattr(t, "quarterly_income_stmt", None)
            qcf = getattr(t, "quarterly_cashflow", None)

            rev = _get_row_series(fin, ["Total Revenue", "Operating Revenue"], tail_n=4)
            cogs = _get_row_series(fin, ["Cost Of Revenue", "Reconciled Cost Of Revenue"], tail_n=4)
            gp = _get_row_series(fin, ["Gross Profit"], tail_n=4)
            ebit = _get_row_series(fin, ["EBIT", "Operating Income"], tail_n=4)
            ebitda = _get_row_series(fin, ["EBITDA", "Normalized EBITDA"], tail_n=4)
            int_exp = _get_row_series(fin, ["Interest Expense", "Interest Expense Non Operating"], tail_n=4)
            pretax = _get_row_series(fin, ["Pretax Income"], tail_n=4)
            tax_prov = _get_row_series(fin, ["Tax Provision"], tail_n=4)
            other_inc = _get_row_series(fin, ["Other Income Expense", "Other Non Operating Income Expenses"], tail_n=4)
            pat = _get_row_series(fin, ["Net Income", "Net Income Common Stockholders"], tail_n=4)
            rd = _get_row_series(fin, ["Research And Development"], tail_n=4)

            assets = _get_row_series(bs, ["Total Assets"], tail_n=4)
            curr_liab = _get_row_series(bs, ["Current Liabilities"], tail_n=4)
            equity = _get_row_series(bs, ["Stockholders Equity", "Total Equity Gross Minority Interest", "Common Stock Equity"], tail_n=4)
            debt = _get_row_series(bs, ["Total Debt"], tail_n=4)
            cash = _get_row_series(bs, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"], tail_n=4)
            receivables = _get_row_series(bs, ["Accounts Receivable", "Receivables"], tail_n=4)
            inventory = _get_row_series(bs, ["Inventory"], tail_n=4)
            payables = _get_row_series(bs, ["Accounts Payable", "Payables"], tail_n=4)

            cfo = _get_row_series(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], tail_n=4)
            capex = _get_row_series(cf, ["Capital Expenditure", "Capital Expenditure Reported"], tail_n=4)
            dep = _get_row_series(cf, ["Depreciation And Amortization", "Depreciation Amortization Depletion"], tail_n=4)

            q_rev = _get_row_series(qfin, ["Total Revenue", "Operating Revenue"], tail_n=5)
            q_gp = _get_row_series(qfin, ["Gross Profit"], tail_n=5)
            q_ebit = _get_row_series(qfin, ["EBIT", "Operating Income"], tail_n=5)
            q_ebitda = _get_row_series(qfin, ["EBITDA", "Normalized EBITDA"], tail_n=5)
            q_int_exp = _get_row_series(qfin, ["Interest Expense", "Interest Expense Non Operating"], tail_n=5)
            q_pretax = _get_row_series(qfin, ["Pretax Income"], tail_n=5)
            q_tax = _get_row_series(qfin, ["Tax Provision"], tail_n=5)
            q_pat = _get_row_series(qfin, ["Net Income", "Net Income Common Stockholders"], tail_n=5)
            q_eps = _get_row_series(qfin, ["Diluted EPS", "Basic EPS"], tail_n=5)
            q_cfo = _get_row_series(qcf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], tail_n=5)

            ref_s = rev if rev is not None else pat
            years = [str(idx.year) if hasattr(idx, "year") else str(idx)[:4] for idx in ref_s.index] if ref_s is not None else []

            return {
                "symbol": ticker + suffix,
                "longName": info.get("longName") or info.get("shortName") or ticker,
                "yf_sector": info.get("sector", "N/A"),
                "yf_industry": info.get("industry", "N/A"),
                "mapped_sector": mapped,
                "marketCap": info.get("marketCap"),
                "enterpriseValue": info.get("enterpriseValue"),
                "evToEbitda": info.get("enterpriseToEbitda"),
                "price": info.get("currentPrice") or info.get("regularMarketPrice"),
                "currency": info.get("currency", ""),
                "pe": info.get("trailingPE"),
                "forwardPE": info.get("forwardPE"),
                "pb": info.get("priceToBook"),
                "roe": info.get("returnOnEquity"),
                "trailingEps": info.get("trailingEps"),
                "revenueGrowth": info.get("revenueGrowth"),
                "earningsQuarterlyGrowth": info.get("earningsQuarterlyGrowth"),
                "instPct": info.get("heldPercentInstitutions"),
                "insiderPct": info.get("heldPercentInsiders"),
                "years": years,
                "rev": rev,
                "cogs": cogs,
                "gp": gp,
                "ebit": ebit,
                "ebitda": ebitda,
                "int_exp": int_exp,
                "pretax": pretax,
                "tax_prov": tax_prov,
                "other_inc": other_inc,
                "pat": pat,
                "rd": rd,
                "assets": assets,
                "curr_liab": curr_liab,
                "equity": equity,
                "debt": debt,
                "cash": cash,
                "receivables": receivables,
                "inventory": inventory,
                "payables": payables,
                "cfo": cfo,
                "capex": capex,
                "dep": dep,
                "q_rev": q_rev,
                "q_gp": q_gp,
                "q_ebit": q_ebit,
                "q_ebitda": q_ebitda,
                "q_int_exp": q_int_exp,
                "q_pretax": q_pretax,
                "q_tax": q_tax,
                "q_pat": q_pat,
                "q_eps": q_eps,
                "q_cfo": q_cfo,
            }
        except Exception:
            continue
    return None


def _series_val_by_year(series, yr: str):
    if series is None or series.empty:
        return None
    for k, v in series.items():
        y_str = str(k.year) if hasattr(k, "year") else str(k)[:4]
        if y_str == yr:
            val = float(v)
            return None if math.isnan(val) else val
    return None


def analyze_deep_forensics(sector_key: str, data: dict):
    if not data or not data.get("years"):
        return None

    years = data["years"]
    curr = data.get("currency", "INR")
    is_fin = (sector_key == "Banking & Financials")

    def fmt_amt(v):
        if v is None:
            return "-"
        return f"₹{v/1e7:,.0f} Cr" if curr == "INR" else f"{v/1e6:,.1f} M"

    roce_vals, cap_emp_list, ebit_list = [], [], []
    for yr in years:
        eb = _series_val_by_year(data.get("ebit"), yr)
        ta = _series_val_by_year(data.get("assets"), yr)
        cl = _series_val_by_year(data.get("curr_liab"), yr)
        ce = (ta - cl) if (ta is not None and cl is not None and ta > cl) else None
        cap_emp_list.append(ce)
        ebit_list.append(eb)
        if not is_fin and eb is not None and ce and ce > 0:
            roce_vals.append((eb / ce) * 100.0)
        else:
            roce_vals.append(None)

    valid_roces = [r for r in roce_vals if r is not None]
    avg_roce = (sum(valid_roces) / len(valid_roces)) if valid_roces else None
    latest_roce = valid_roces[-1] if valid_roces else None

    inc_roce = None
    if not is_fin and len(years) >= 2:
        eb0, eb1 = ebit_list[0], ebit_list[-1]
        ce0, ce1 = cap_emp_list[0], cap_emp_list[-1]
        if eb0 is not None and eb1 is not None and ce0 is not None and ce1 is not None:
            d_ce = ce1 - ce0
            d_eb = eb1 - eb0
            if d_ce > 0:
                inc_roce = (d_eb / d_ce) * 100.0

    dupont_rows = []
    tax_b_l, int_b_l, op_m_l, ast_t_l, lev_l, roe_dup_l = [], [], [], [], [], []
    for yr in years:
        rv = _series_val_by_year(data.get("rev"), yr)
        eb = _series_val_by_year(data.get("ebit"), yr)
        pbt = _series_val_by_year(data.get("pretax"), yr)
        pt = _series_val_by_year(data.get("pat"), yr)
        ta = _series_val_by_year(data.get("assets"), yr)
        eq = _series_val_by_year(data.get("equity"), yr)

        tb = (pt / pbt) if (pt is not None and pbt and pbt > 0) else None
        ib = (pbt / eb) if (pbt is not None and eb and eb > 0) else None
        om = (eb / rv * 100.0) if (eb is not None and rv and rv > 0) else None
        at = (rv / ta) if (rv is not None and ta and ta > 0) else None
        lv = (ta / eq) if (ta is not None and eq and eq > 0) else None
        dp_roe = (pt / eq * 100.0) if (pt is not None and eq and eq > 0) else None

        tax_b_l.append(f"{tb:.2f}x" if tb is not None else "-")
        int_b_l.append(f"{ib:.2f}x" if ib is not None else "-")
        op_m_l.append(f"{om:.1f}%" if om is not None else "-")
        ast_t_l.append(f"{at:.2f}x" if at is not None else "-")
        lev_l.append(f"{lv:.2f}x" if lv is not None else "-")
        roe_dup_l.append(f"{dp_roe:.1f}%" if dp_roe is not None else "-")

    if any(x != "-" for x in roe_dup_l):
        if not is_fin:
            dupont_rows.append(("Operating Margin (EBIT / Rev)", op_m_l))
            dupont_rows.append(("Interest Burden (PBT / EBIT)", int_b_l))
        dupont_rows.append(("Tax Retention (PAT / PBT)", tax_b_l))
        dupont_rows.append(("Asset Turnover (Rev / Assets)", ast_t_l))
        dupont_rows.append(("Financial Leverage (Assets / Eq)", lev_l))
        dupont_rows.append(("Computed ROE (PAT / Equity)", roe_dup_l))

    fcf_vals, fcf_pat_vals, capex_dep_vals = [], [], []
    cum_fcf, cum_pat_fcf = 0.0, 0.0
    for yr in years:
        cf_v = _series_val_by_year(data.get("cfo"), yr)
        cx_v = _series_val_by_year(data.get("capex"), yr)
        dp_v = _series_val_by_year(data.get("dep"), yr)
        pt_v = _series_val_by_year(data.get("pat"), yr)

        cx_abs = abs(cx_v) if cx_v is not None else None
        fcf_v = (cf_v - cx_abs) if (cf_v is not None and cx_abs is not None) else None
        fcf_vals.append(fcf_v)
        if fcf_v is not None and pt_v is not None and pt_v > 0:
            cum_fcf += fcf_v
            cum_pat_fcf += pt_v
            fcf_pat_vals.append(f"{(fcf_v / pt_v) * 100.0:.0f}%")
        else:
            fcf_pat_vals.append("-")

        if cx_abs is not None and dp_v and dp_v > 0:
            capex_dep_vals.append(f"{cx_abs / dp_v:.2f}x")
        else:
            capex_dep_vals.append("-")

    cum_fcf_pat_pct = (cum_fcf / cum_pat_fcf * 100.0) if cum_pat_fcf > 0 else None

    deb_days_l, inv_days_l, pay_days_l, ccc_l, deb_nums = [], [], [], [], []
    for yr in years:
        rv = _series_val_by_year(data.get("rev"), yr)
        cg = _series_val_by_year(data.get("cogs"), yr)
        cost_base = abs(cg) if (cg is not None and abs(cg) > 0) else rv
        rc = _series_val_by_year(data.get("receivables"), yr)
        iv = _series_val_by_year(data.get("inventory"), yr)
        py = _series_val_by_year(data.get("payables"), yr)

        dd = (rc / rv * 365.0) if (rc is not None and rv and rv > 0) else None
        id_ = (iv / cost_base * 365.0) if (iv is not None and cost_base and cost_base > 0) else None
        pd = (py / cost_base * 365.0) if (py is not None and cost_base and cost_base > 0) else None

        deb_days_l.append(f"{dd:.0f}d" if dd is not None else "-")
        inv_days_l.append(f"{id_:.0f}d" if id_ is not None else "-")
        pay_days_l.append(f"{pd:.0f}d" if pd is not None else "-")
        deb_nums.append(dd)

        if dd is not None and (id_ is not None or pd is not None):
            ccc = dd + (id_ or 0.0) - (pd or 0.0)
            ccc_l.append(f"{ccc:.0f}d")
        else:
            ccc_l.append("-")

    accrual_l, other_inc_l = [], []
    latest_accrual, latest_other_share = None, None
    for yr in years:
        pt = _series_val_by_year(data.get("pat"), yr)
        cf_v = _series_val_by_year(data.get("cfo"), yr)
        ta = _series_val_by_year(data.get("assets"), yr)
        pbt = _series_val_by_year(data.get("pretax"), yr)
        oi = _series_val_by_year(data.get("other_inc"), yr)

        if not is_fin and pt is not None and cf_v is not None and ta and ta > 0:
            acc_pct = ((pt - cf_v) / ta) * 100.0
            accrual_l.append(f"{acc_pct:+.1f}%")
            latest_accrual = acc_pct
        else:
            accrual_l.append("-")

        if oi is not None and pbt and pbt > 0:
            oi_pct = (oi / pbt) * 100.0
            other_inc_l.append(f"{oi_pct:.1f}%")
            latest_other_share = oi_pct
        else:
            other_inc_l.append("-")

    mcap = data.get("marketCap")
    ev = data.get("enterpriseValue")
    pe = data.get("pe")
    fpe = data.get("forwardPE")
    ev_ebitda = data.get("evToEbitda")
    pat_cagr = _calc_cagr(data.get("pat"))

    peg_ratio = (pe / pat_cagr) if (isinstance(pe, (int, float)) and pe > 0 and pat_cagr and pat_cagr > 0) else None
    latest_cfo = float(data["cfo"].iloc[-1]) if (data.get("cfo") is not None and not data["cfo"].empty) else None
    latest_ebitda = float(data["ebitda"].iloc[-1]) if (data.get("ebitda") is not None and not data["ebitda"].empty) else None
    latest_fcf = fcf_vals[-1] if fcf_vals else None

    if not isinstance(ev_ebitda, (int, float)) and isinstance(ev, (int, float)) and latest_ebitda and latest_ebitda > 0:
        ev_ebitda = ev / latest_ebitda

    ev_cfo = (ev / latest_cfo) if (isinstance(ev, (int, float)) and ev > 0 and latest_cfo and latest_cfo > 0) else None
    fcf_yield = (latest_fcf / mcap * 100.0) if (latest_fcf is not None and isinstance(mcap, (int, float)) and mcap > 0) else None

    valuation_cards = [
        ("Trailing P/E", f"{pe:.1f}x" if isinstance(pe, (int, float)) else "N/A", "Current price vs. TTM earnings"),
        ("Forward P/E", f"{fpe:.1f}x" if isinstance(fpe, (int, float)) else "N/A", "Consensus 1-yr forward multiple"),
        ("PEG Ratio (3Y PAT)", f"{peg_ratio:.2f}x" if peg_ratio is not None else "N/A", "P/E divided by 3-Yr PAT CAGR"),
        ("EV / EBITDA", f"{ev_ebitda:.1f}x" if isinstance(ev_ebitda, (int, float)) else "N/A", "Capital-structure neutral multiple"),
        ("EV / CFO", f"{ev_cfo:.1f}x" if ev_cfo is not None else "N/A", "Enterprise value vs. operating cash"),
        ("FCF Yield %", f"{fcf_yield:+.2f}%" if fcf_yield is not None else "N/A", "Free cash flow / Market Cap"),
    ]

    insights = []
    if not is_fin and latest_roce is not None:
        if latest_roce >= 20.0:
            insights.append(("BENCHMARK MET", f"Capital Efficiency Observation: Latest pre-tax ROCE is {latest_roce:.1f}% (3-Yr Avg: {avg_roce:.1f}%), exceeding the 12.0% reference hurdle rate."))
        elif latest_roce < 12.0:
            insights.append(("HURDLE WATCH", f"Capital Return Observation: Latest pre-tax ROCE is {latest_roce:.1f}% (3-Yr Avg: {avg_roce:.1f}%), below the 12.0% reference hurdle rate."))

    if inc_roce is not None and avg_roce is not None:
        if inc_roce > avg_roce + 3.0:
            insights.append(("EFFICIENCY DELTA", f"Incremental Capital Spread: Incremental ROCE on newly deployed capital is {inc_roce:.1f}% vs. 3-Yr average {avg_roce:.1f}%."))
        elif inc_roce < avg_roce - 5.0:
            insights.append(("CAPEX PHASE", f"Incremental Capital Spread: Incremental ROCE is {inc_roce:.1f}% vs. 3-Yr average {avg_roce:.1f}% (reflects ongoing CWIP ramp-up or lower incremental margins)."))

    if not is_fin and len(deb_nums) >= 2 and deb_nums[0] is not None and deb_nums[-1] is not None:
        d_deb = deb_nums[-1] - deb_nums[0]
        if d_deb >= 18.0:
            insights.append(("VARIANCE ALERT", f"Receivables Cycle Shift: Debtor days increased by +{d_deb:.0f} days (from {deb_nums[0]:.0f}d to {deb_nums[-1]:.0f}d)."))
        elif d_deb <= -10.0:
            insights.append(("BENCHMARK MET", f"Receivables Cycle Shift: Debtor days decreased by {abs(d_deb):.0f} days (from {deb_nums[0]:.0f}d to {deb_nums[-1]:.0f}d)."))

    if not is_fin and latest_accrual is not None:
        if latest_accrual > 6.0:
            insights.append(("VARIANCE ALERT", f"Accrual Spread ({latest_accrual:+.1f}% of Assets): Reported PAT exceeds operating cash flow due to working-capital or non-cash items."))
        elif latest_accrual < -2.0:
            insights.append(("BENCHMARK MET", f"Cash Conversion Observation (Accrual Ratio {latest_accrual:+.1f}%): Operating cash flow exceeds reported PAT."))

    if latest_other_share is not None and latest_other_share > 22.0:
        insights.append(("NOTE", f"Non-Operating Income Share: Other Income represents {latest_other_share:.1f}% of PBT."))

    if cum_fcf_pat_pct is not None:
        if cum_fcf_pat_pct >= 65.0:
            insights.append(("BENCHMARK MET", f"Free Cash Flow Ratio: 3-Year cumulative FCF equals {cum_fcf_pat_pct:.0f}% of cumulative PAT post-CapEx."))
        elif cum_fcf_pat_pct < 0:
            insights.append(("CAPEX PHASE", f"Capital Expenditure Cycle: 3-Year cumulative FCF is negative ({cum_fcf_pat_pct:.0f}% of PAT) due to CapEx outflows exceeding operating cash flow."))

    forensic_rows = []
    if not is_fin and any(r is not None for r in roce_vals):
        forensic_rows.append(("Pre-Tax ROCE %", [f"{r:.1f}%" if r is not None else "-" for r in roce_vals]))
    if any(v is not None for v in fcf_vals):
        forensic_rows.append(("Free Cash Flow (CFO - CapEx)", [fmt_amt(v) for v in fcf_vals]))
        forensic_rows.append(("FCF / PAT Conversion %", fcf_pat_vals))
    if any(x != "-" for x in capex_dep_vals):
        forensic_rows.append(("CapEx / Depreciation (Growth Ratio)", capex_dep_vals))
    if not is_fin:
        if any(x != "-" for x in deb_days_l):
            forensic_rows.append(("Debtor (Receivable) Days", deb_days_l))
        if any(x != "-" for x in inv_days_l):
            forensic_rows.append(("Inventory Days", inv_days_l))
        if any(x != "-" for x in pay_days_l):
            forensic_rows.append(("Payable Days", pay_days_l))
        if any(x != "-" for x in ccc_l):
            forensic_rows.append(("Cash Conversion Cycle (CCC)", ccc_l))
        if any(x != "-" for x in accrual_l):
            forensic_rows.append(("Sloan Accrual Ratio ((PAT-CFO)/Assets)", accrual_l))
    if any(x != "-" for x in other_inc_l):
        forensic_rows.append(("Other Income % of PBT", other_inc_l))

    return {
        "years": years,
        "latest_roce": latest_roce,
        "avg_roce": avg_roce,
        "inc_roce": inc_roce,
        "cum_fcf_pat_pct": cum_fcf_pat_pct,
        "peg_ratio": peg_ratio,
        "fcf_yield": fcf_yield,
        "forensic_rows": forensic_rows,
        "dupont_rows": dupont_rows,
        "valuation_cards": valuation_cards,
        "insights": insights,
    }


def analyze_quarterly_and_sensitivity(sector_key: str, data: dict, custom_growth_pct: float = None, custom_pe: float = None):
    if not data:
        return None

    q_rev = data.get("q_rev")
    q_gp = data.get("q_gp")
    q_ebit = data.get("q_ebit")
    q_ebitda = data.get("q_ebitda")
    q_int = data.get("q_int_exp")
    q_pretax = data.get("q_pretax")
    q_tax = data.get("q_tax")
    q_pat = data.get("q_pat")
    q_eps = data.get("q_eps")
    q_cfo = data.get("q_cfo")
    curr = data.get("currency", "INR")
    cmp = data.get("price")

    ref_q = q_rev if (q_rev is not None and not q_rev.empty) else q_pat
    if ref_q is None or ref_q.empty:
        return None

    q_indices = list(ref_q.index)
    q_labels = [_format_quarter_label(idx) for idx in q_indices]

    def _fmt_amt(val):
        if val is None or (isinstance(val, float) and math.isnan(val)):
            return "-"
        return f"₹{val/1e7:,.0f} Cr" if curr == "INR" else f"{val/1e6:,.1f} M"

    def _lookup_val(series, idx):
        if series is None or series.empty or idx not in series.index:
            return None
        v = float(series.loc[idx])
        return None if math.isnan(v) else v

    q_rows = []
    rev_vals = [_lookup_val(q_rev, idx) for idx in q_indices]
    gp_vals = [_lookup_val(q_gp, idx) for idx in q_indices]
    op_series = q_ebit if (q_ebit is not None and not q_ebit.empty) else q_ebitda
    op_label = "Operating Profit (EBIT)" if (q_ebit is not None and not q_ebit.empty) else "EBITDA"
    op_vals = [_lookup_val(op_series, idx) for idx in q_indices]
    int_vals = [_lookup_val(q_int, idx) for idx in q_indices]
    pbt_vals = [_lookup_val(q_pretax, idx) for idx in q_indices]
    tax_vals = [_lookup_val(q_tax, idx) for idx in q_indices]
    pat_vals = [_lookup_val(q_pat, idx) for idx in q_indices]
    eps_vals = [_lookup_val(q_eps, idx) for idx in q_indices]
    cfo_vals = [_lookup_val(q_cfo, idx) for idx in q_indices]

    if any(v is not None for v in rev_vals):
        q_rows.append(("Quarterly Revenue", [_fmt_amt(v) for v in rev_vals]))
        qoq_rev = ["-"]
        for i in range(1, len(rev_vals)):
            prev_v, cur_v = rev_vals[i - 1], rev_vals[i]
            if prev_v and cur_v and prev_v > 0:
                qoq_rev.append(f"{((cur_v - prev_v) / prev_v) * 100.0:+.1f}%")
            else:
                qoq_rev.append("-")
        q_rows.append(("Revenue QoQ Delta", qoq_rev))

    gm_nums = []
    if any(v is not None for v in gp_vals) and any(v is not None for v in rev_vals):
        gm_str = []
        for r_v, g_v in zip(rev_vals, gp_vals):
            if r_v and g_v is not None and r_v > 0:
                gm = (g_v / r_v) * 100.0
                gm_str.append(f"{gm:.1f}%")
                gm_nums.append(gm)
            else:
                gm_str.append("-")
                gm_nums.append(None)
        q_rows.append(("Gross Margin %", gm_str))

    opm_nums = []
    if any(v is not None for v in op_vals):
        q_rows.append((op_label, [_fmt_amt(v) for v in op_vals]))
        if any(v is not None for v in rev_vals):
            op_margins = []
            for r_v, o_v in zip(rev_vals, op_vals):
                if r_v and o_v is not None and r_v > 0:
                    om = (o_v / r_v) * 100.0
                    op_margins.append(f"{om:.1f}%")
                    opm_nums.append(om)
                else:
                    op_margins.append("-")
                    opm_nums.append(None)
            q_rows.append((f"{op_label.split()[0]} Operating Margin %", op_margins))

    if any(v is not None for v in int_vals) and any(v is not None for v in op_vals):
        int_burden = []
        for o_v, i_v in zip(op_vals, int_vals):
            if o_v and i_v is not None and o_v > 0:
                int_burden.append(f"{(abs(i_v) / o_v) * 100.0:.1f}%")
            else:
                int_burden.append("-")
        if any(x != "-" for x in int_burden):
            q_rows.append(("Interest Burden (Int / EBIT %)", int_burden))

    if any(v is not None for v in pat_vals):
        q_rows.append(("Quarterly Net Profit (PAT)", [_fmt_amt(v) for v in pat_vals]))
        qoq_pat = ["-"]
        for i in range(1, len(pat_vals)):
            prev_v, cur_v = pat_vals[i - 1], pat_vals[i]
            if prev_v and cur_v is not None and prev_v > 0:
                qoq_pat.append(f"{((cur_v - prev_v) / prev_v) * 100.0:+.1f}%")
            else:
                qoq_pat.append("-")
        q_rows.append(("PAT QoQ Delta", qoq_pat))

    if any(v is not None for v in tax_vals) and any(v is not None for v in pbt_vals):
        etr_str = []
        for pb_v, tx_v in zip(pbt_vals, tax_vals):
            if pb_v and tx_v is not None and pb_v > 0:
                etr_str.append(f"{(tx_v / pb_v) * 100.0:.1f}%")
            else:
                etr_str.append("-")
        if any(x != "-" for x in etr_str):
            q_rows.append(("Effective Tax Rate %", etr_str))

    if any(v is not None for v in cfo_vals):
        q_rows.append(("Quarterly Operating Cash Flow", [_fmt_amt(v) for v in cfo_vals]))

    if any(v is not None for v in eps_vals):
        q_rows.append(("Diluted EPS", [f"{v:.2f}" if v is not None else "-" for v in eps_vals]))

    valid_pat = [v for v in pat_vals if v is not None]
    valid_rev = [v for v in rev_vals if v is not None]
    valid_op = [v for v in op_vals if v is not None]

    latest_qoq_rev = ((valid_rev[-1] - valid_rev[-2]) / valid_rev[-2] * 100.0) if (len(valid_rev) >= 2 and valid_rev[-2] > 0) else None
    latest_qoq_pat = ((valid_pat[-1] - valid_pat[-2]) / valid_pat[-2] * 100.0) if (len(valid_pat) >= 2 and valid_pat[-2] > 0) else None

    yoy_pat_q = None
    if len(valid_pat) >= 5 and valid_pat[-5] > 0:
        yoy_pat_q = ((valid_pat[-1] - valid_pat[-5]) / valid_pat[-5]) * 100.0
    elif isinstance(data.get("earningsQuarterlyGrowth"), (int, float)):
        yoy_pat_q = data["earningsQuarterlyGrowth"] * 100.0

    yoy_rev_q = None
    if len(valid_rev) >= 5 and valid_rev[-5] > 0:
        yoy_rev_q = ((valid_rev[-1] - valid_rev[-5]) / valid_rev[-5]) * 100.0
    elif isinstance(data.get("revenueGrowth"), (int, float)):
        yoy_rev_q = data["revenueGrowth"] * 100.0

    yoy_op_q = None
    if len(valid_op) >= 5 and valid_op[-5] > 0:
        yoy_op_q = ((valid_op[-1] - valid_op[-5]) / valid_op[-5]) * 100.0

    ttm_comparison = []
    if len(valid_rev) >= 4 and data.get("rev") is not None and not data["rev"].empty:
        ttm_r = sum(valid_rev[-4:])
        fy_r = float(data["rev"].iloc[-1])
        if fy_r > 0:
            ttm_comparison.append(("TTM Revenue vs. Last FY", _fmt_amt(ttm_r), _fmt_amt(fy_r), f"{((ttm_r - fy_r) / fy_r) * 100.0:+.1f}%"))

    if len(valid_op) >= 4:
        ann_op_s = data.get("ebit") if (data.get("ebit") is not None and not data["ebit"].empty) else data.get("ebitda")
        if ann_op_s is not None and not ann_op_s.empty:
            ttm_o = sum(valid_op[-4:])
            fy_o = float(ann_op_s.iloc[-1])
            if fy_o > 0:
                ttm_comparison.append((f"TTM {op_label.split()[0]} vs. Last FY", _fmt_amt(ttm_o), _fmt_amt(fy_o), f"{((ttm_o - fy_o) / fy_o) * 100.0:+.1f}%"))

    if len(valid_pat) >= 4 and data.get("pat") is not None and not data["pat"].empty:
        ttm_p = sum(valid_pat[-4:])
        fy_p = float(data["pat"].iloc[-1])
        if fy_p > 0:
            ttm_comparison.append(("TTM Net Profit vs. Last FY", _fmt_amt(ttm_p), _fmt_amt(fy_p), f"{((ttm_p - fy_p) / fy_p) * 100.0:+.1f}%"))

    qtr_signals = []
    valid_opm = [m for m in opm_nums if m is not None]
    if len(valid_opm) >= 2:
        opm_diff_qoq = valid_opm[-1] - valid_opm[-2]
        if opm_diff_qoq >= 1.5:
            qtr_signals.append(("MARGIN EXPANSION", f"Sequential Operating Margin Delta: +{opm_diff_qoq*100:.0f} bps QoQ ({valid_opm[-2]:.1f}% -> {valid_opm[-1]:.1f}%)."))
        elif opm_diff_qoq <= -1.5:
            qtr_signals.append(("MARGIN CONTRACTION", f"Sequential Operating Margin Delta: {opm_diff_qoq*100:.0f} bps QoQ ({valid_opm[-2]:.1f}% -> {valid_opm[-1]:.1f}%)."))

    if yoy_op_q is not None and yoy_rev_q is not None:
        if yoy_op_q > yoy_rev_q + 5.0 and yoy_rev_q > 0:
            qtr_signals.append(("OPERATING LEVERAGE", f"YoY Operating Spread: Quarterly {op_label.split()[0]} changed {yoy_op_q:+.1f}% YoY vs. Revenue change of {yoy_rev_q:+.1f}% YoY."))
        elif yoy_op_q < yoy_rev_q - 8.0:
            qtr_signals.append(("COST ABSORPTION", f"YoY Operating Spread: Quarterly {op_label.split()[0]} ({yoy_op_q:+.1f}% YoY) trailed Revenue ({yoy_rev_q:+.1f}% YoY)."))

    valid_gm = [g for g in gm_nums if g is not None]
    if len(valid_gm) >= 5:
        gm_yoy_bps = (valid_gm[-1] - valid_gm[-5]) * 100.0
        if abs(gm_yoy_bps) >= 150:
            tag = "GROSS MARGIN +BPS" if gm_yoy_bps > 0 else "GROSS MARGIN -BPS"
            qtr_signals.append((tag, f"Gross Margin YoY Shift: {gm_yoy_bps:+.0f} bps YoY ({valid_gm[-5]:.1f}% -> {valid_gm[-1]:.1f}%)."))

    growth_candidates = []
    if yoy_pat_q is not None and -40 <= yoy_pat_q <= 60:
        growth_candidates.append(yoy_pat_q / 100.0)
    if yoy_rev_q is not None and -30 <= yoy_rev_q <= 50:
        growth_candidates.append(yoy_rev_q / 100.0)
    rev_cagr = _calc_cagr(data.get("rev"))
    if rev_cagr is not None and -20 <= rev_cagr <= 45:
        growth_candidates.append(rev_cagr / 100.0)
    pat_cagr = _calc_cagr(data.get("pat"))
    if pat_cagr is not None and -25 <= pat_cagr <= 50:
        growth_candidates.append(pat_cagr / 100.0)

    if custom_growth_pct is not None:
        base_ann_g = custom_growth_pct / 100.0
    else:
        raw_ann_g = (sum(growth_candidates) / len(growth_candidates)) if growth_candidates else 0.12
        base_ann_g = max(-0.10, min(0.32, raw_ann_g))

    high_ann_g = min(0.45, base_ann_g + 0.08)
    low_ann_g = max(-0.20, base_ann_g - 0.08)

    if base_ann_g >= 0.15 and (latest_qoq_pat is None or latest_qoq_pat >= 0):
        momentum_tag = "HISTORICAL GROWTH RATE: >= 15% ANN."
    elif base_ann_g >= 0.06:
        momentum_tag = "HISTORICAL GROWTH RATE: 6%–15% ANN."
    else:
        momentum_tag = "HISTORICAL GROWTH RATE: < 6% ANN."

    forecast_quarters = _next_quarter_labels(q_indices[-1], count=4)
    forecast_table = []
    methodology_note = ""

    if isinstance(cmp, (int, float)) and cmp > 0:
        valid_eps = [v for v in eps_vals if v is not None]
        if len(valid_eps) >= 4:
            ttm_eps = sum(valid_eps[-4:])
        elif isinstance(data.get("trailingEps"), (int, float)) and data["trailingEps"] > 0:
            ttm_eps = float(data["trailingEps"])
        else:
            ttm_eps = None

        pe = data.get("pe")
        if not isinstance(pe, (int, float)) or pe <= 0:
            pe = (cmp / ttm_eps) if (ttm_eps and ttm_eps > 0) else 20.0

        anchor_pe = float(custom_pe) if (custom_pe and custom_pe > 0) else max(8.0, min(65.0, float(pe)))

        for step in range(1, 5):
            frac = step / 4.0
            base_earn_factor = (1.0 + base_ann_g) ** frac
            high_earn_factor = (1.0 + high_ann_g) ** frac
            low_earn_factor = (1.0 + low_ann_g) ** frac

            if custom_pe and custom_pe > 0 and ttm_eps and ttm_eps > 0:
                low_px = (ttm_eps * low_earn_factor) * anchor_pe
                base_px = (ttm_eps * base_earn_factor) * anchor_pe
                high_px = (ttm_eps * high_earn_factor) * anchor_pe
            else:
                pe_reversion = (anchor_pe / float(pe)) ** (0.35 * frac) if (isinstance(pe, (int, float)) and pe > 0) else 1.0
                low_px = cmp * low_earn_factor * pe_reversion
                base_px = cmp * base_earn_factor * pe_reversion
                high_px = cmp * high_earn_factor * pe_reversion

            ordered = sorted([low_px, base_px, high_px])
            low_px, base_px, high_px = ordered[0], ordered[1], ordered[2]
            base_chg = ((base_px - cmp) / cmp) * 100.0

            proj_eps_str = f"{ttm_eps * base_earn_factor:.2f}" if (ttm_eps and ttm_eps > 0) else "N/A"
            forecast_table.append({
                "quarter": forecast_quarters[step - 1],
                "proj_ttm_eps": proj_eps_str,
                "low": low_px,
                "base": base_px,
                "high": high_px,
                "base_variance": base_chg,
            })

        rate_label = "User-Selected Input" if custom_growth_pct is not None else "Historical Blended Rate"
        methodology_note = (
            f"Mathematical Sensitivity Matrix (Not a Price Target): Compounded strictly from TTM EPS "
            f"at annualized growth rates of {low_ann_g*100:+.1f}% (Low -8%), {base_ann_g*100:+.1f}% ({rate_label}), "
            f"and {high_ann_g*100:+.1f}% (High +8%) using a {anchor_pe:.1f}x P/E constant."
        )

    return {
        "q_labels": q_labels,
        "q_rows": q_rows,
        "momentum_tag": momentum_tag,
        "latest_qoq_rev": latest_qoq_rev,
        "latest_qoq_pat": latest_qoq_pat,
        "yoy_rev_q": yoy_rev_q,
        "yoy_pat_q": yoy_pat_q,
        "yoy_op_q": yoy_op_q,
        "ttm_comparison": ttm_comparison,
        "qtr_signals": qtr_signals,
        "base_ann_g": base_ann_g * 100.0,
        "forecast_table": forecast_table,
        "methodology_note": methodology_note,
    }


def evaluate_3yr_fundamental_health(sector_key: str, data: dict):
    if not data or not data.get("years"):
        return None

    checks = []
    score = 0
    max_score = 0

    def add_check(weight: int, passed, title: str, detail: str):
        nonlocal score, max_score
        if passed is None:
            checks.append(("N/A", title, detail))
            return
        max_score += weight
        if passed:
            score += weight
            checks.append(("MET", title, detail))
        else:
            checks.append(("FLAG", title, detail))

    rev = data.get("rev")
    pat = data.get("pat")
    ebit = data.get("ebit")
    ebitda = data.get("ebitda")
    gp = data.get("gp")
    int_exp = data.get("int_exp")
    rd = data.get("rd")
    assets = data.get("assets")
    equity = data.get("equity")
    debt = data.get("debt")
    cash = data.get("cash")
    receivables = data.get("receivables")
    cfo = data.get("cfo")
    pb = data.get("pb")
    pe = data.get("pe")

    rev_cagr = _calc_cagr(rev)
    if rev_cagr is not None:
        add_check(15, rev_cagr >= 9.0, "3-Year Revenue Growth (CAGR)", f"{rev_cagr:.1f}% CAGR over {len(rev)-1} yrs (Benchmark: >= 9.0%)")

    pat_cagr = _calc_cagr(pat)
    if pat is not None and len(pat) >= 2:
        all_positive = all(v > 0 for v in pat.values)
        if pat_cagr is not None:
            add_check(15, all_positive and pat_cagr >= 11.0, "3-Year Net Profit (PAT) Trajectory", f"{pat_cagr:.1f}% CAGR | Positive in all yrs: {'Yes' if all_positive else 'No'} (Benchmark: >= 11% & positive)")
        else:
            add_check(15, all_positive, "3-Year Net Profit (PAT) Consistency", f"Positive PAT in all {len(pat)} years: {'Yes' if all_positive else 'No'}")

    if sector_key != "Banking & Financials" and cfo is not None and pat is not None:
        common_idx = cfo.index.intersection(pat.index)
        if len(common_idx) >= 2:
            cum_cfo = float(cfo.loc[common_idx].sum())
            cum_pat = float(pat.loc[common_idx].sum())
            if cum_pat > 0:
                ratio = (cum_cfo / cum_pat) * 100.0
                add_check(20, ratio >= 80.0, "Cash Flow Quality (3-Yr Cum. CFO / PAT)", f"{ratio:.0f}% of profits converted to operating cash (Benchmark: >= 80%)")

    if pat is not None and equity is not None:
        common_idx = pat.index.intersection(equity.index)
        if len(common_idx) >= 1:
            roes = [(float(pat.loc[i]) / float(equity.loc[i])) * 100.0 for i in common_idx if float(equity.loc[i]) > 0]
            if roes:
                avg_roe = sum(roes) / len(roes)
                add_check(15, avg_roe >= 14.0, "3-Year Average ROE vs. Reference Hurdle", f"Avg ROE: {avg_roe:.1f}% across {len(roes)} yrs (Benchmark: >= 14%)")

    if sector_key == "Banking & Financials":
        if pat is not None and assets is not None:
            common_idx = pat.index.intersection(assets.index)
            roas = [(float(pat.loc[i]) / float(assets.loc[i])) * 100.0 for i in common_idx if float(assets.loc[i]) > 0]
            if roas:
                avg_roa = sum(roas) / len(roas)
                add_check(20, avg_roa >= 1.25, "[Sector] 3-Yr Average Return on Assets (RoA)", f"Avg RoA: {avg_roa:.2f}% (Banks benchmark >= 1.25%-1.5%; NBFCs >= 2.5%)")
        if isinstance(pb, (int, float)):
            add_check(15, pb <= 4.5, "[Sector] Price-to-Book (P/B) Multiple Check", f"Current P/B: {pb:.2f}x (Benchmark zone: <= 4.5x)")

    elif sector_key == "Information Technology & ER&D":
        if ebit is not None and rev is not None:
            common_idx = ebit.index.intersection(rev.index)
            margins = [(float(ebit.loc[i]) / float(rev.loc[i])) * 100.0 for i in common_idx if float(rev.loc[i]) > 0]
            if margins:
                avg_m = sum(margins) / len(margins)
                add_check(20, avg_m >= 14.0, "[Sector] 3-Yr Average EBIT Margin", f"Avg EBIT Margin: {avg_m:.1f}% (IT/ER&D benchmark: >= 14%)")
        if cfo is not None and ebitda is not None:
            common_idx = cfo.index.intersection(ebitda.index)
            if len(common_idx) >= 1 and float(ebitda.loc[common_idx].sum()) > 0:
                conv = (float(cfo.loc[common_idx].sum()) / float(ebitda.loc[common_idx].sum())) * 100.0
                add_check(15, conv >= 80.0, "[Sector] 3-Yr Cash Conversion (OCF / EBITDA)", f"{conv:.0f}% (Benchmark: >= 80%)")

    elif sector_key in ("FMCG & Consumer Staples", "Consumer Discretionary, Retail & QSR"):
        if gp is not None and rev is not None:
            common_idx = gp.index.intersection(rev.index)
            gms = [(float(gp.loc[i]) / float(rev.loc[i])) * 100.0 for i in common_idx if float(rev.loc[i]) > 0]
            if gms:
                avg_gm = sum(gms) / len(gms)
                target_gm = 35.0 if "FMCG" in sector_key else 30.0
                add_check(20, avg_gm >= target_gm, "[Sector] 3-Yr Average Gross Margin", f"Avg Gross Margin: {avg_gm:.1f}% (Benchmark: >= {target_gm:.0f}%)")
        if debt is not None and equity is not None and float(equity.iloc[-1]) > 0:
            latest_de = float(debt.iloc[-1]) / float(equity.iloc[-1])
            add_check(15, latest_de <= 0.6, "[Sector] Balance Sheet Leverage (Debt/Equity)", f"Latest D/E: {latest_de:.2f}x (Benchmark: <= 0.60x)")

    elif sector_key == "Pharmaceuticals, APIs & Healthcare":
        if rd is not None and rev is not None:
            common_idx = rd.index.intersection(rev.index)
            rds = [(float(rd.loc[i]) / float(rev.loc[i])) * 100.0 for i in common_idx if float(rev.loc[i]) > 0]
            if rds:
                avg_rd = sum(rds) / len(rds)
                add_check(20, avg_rd >= 3.5, "[Sector] 3-Yr R&D Investment (% of Revenue)", f"Avg R&D Spend: {avg_rd:.1f}% (Benchmark: >= 3.5%-6%)")
        elif ebitda is not None and rev is not None:
            common_idx = ebitda.index.intersection(rev.index)
            oms = [(float(ebitda.loc[i]) / float(rev.loc[i])) * 100.0 for i in common_idx if float(rev.loc[i]) > 0]
            if oms:
                avg_om = sum(oms) / len(oms)
                add_check(20, avg_om >= 18.0, "[Sector] 3-Yr Average EBITDA Margin", f"Avg EBITDA Margin: {avg_om:.1f}% (Benchmark: >= 18%)")
        if debt is not None and equity is not None and float(equity.iloc[-1]) > 0:
            latest_de = float(debt.iloc[-1]) / float(equity.iloc[-1])
            add_check(15, latest_de <= 0.6, "[Sector] Balance Sheet Leverage (Debt/Equity)", f"Latest D/E: {latest_de:.2f}x (Benchmark: <= 0.60x)")

    elif sector_key in ("Specialty Chemicals & Agrochemicals", "Textiles, Apparels & EMS / Defence"):
        if ebitda is not None and rev is not None:
            common_idx = ebitda.index.intersection(rev.index)
            oms = [(float(ebitda.loc[i]) / float(rev.loc[i])) * 100.0 for i in common_idx if float(rev.loc[i]) > 0]
            if oms:
                avg_om = sum(oms) / len(oms)
                target_om = 15.0 if "Chemicals" in sector_key else 10.0
                add_check(20, avg_om >= target_om, "[Sector] 3-Yr Average EBITDA Margin", f"Avg EBITDA Margin: {avg_om:.1f}% (Benchmark: >= {target_om:.0f}%)")
        if debt is not None and equity is not None and float(equity.iloc[-1]) > 0:
            latest_de = float(debt.iloc[-1]) / float(equity.iloc[-1])
            add_check(15, latest_de <= 0.7, "[Sector] Balance Sheet Leverage (Debt/Equity)", f"Latest D/E: {latest_de:.2f}x (Benchmark: <= 0.70x)")

    elif sector_key in ("Automobiles & Auto Ancillaries", "Capital Goods, Engineering & Infrastructure", "Logistics, Ports & Railways"):
        if ebit is not None and int_exp is not None:
            latest_int = abs(float(int_exp.iloc[-1]))
            latest_ebit = float(ebit.iloc[-1])
            icr = (latest_ebit / latest_int) if latest_int > 0 else 20.0
            add_check(20, icr >= 4.0, "[Sector] Interest Coverage Ratio (EBIT / Interest)", f"Latest ICR: {icr:.1f}x (Benchmark: >= 4.0x)")
        if receivables is not None and rev is not None and float(rev.iloc[-1]) > 0:
            rec_days = (float(receivables.iloc[-1]) / float(rev.iloc[-1])) * 365.0
            add_check(15, rec_days <= 95.0, "[Sector] Working Capital Discipline (Receivable Days)", f"Latest Debtor Days: {rec_days:.0f} days (Benchmark: <= 95 days)")
        elif debt is not None and equity is not None and float(equity.iloc[-1]) > 0:
            latest_de = float(debt.iloc[-1]) / float(equity.iloc[-1])
            add_check(15, latest_de <= 0.8, "[Sector] Debt-to-Equity Discipline", f"Latest D/E: {latest_de:.2f}x (Benchmark: <= 0.80x)")

    elif sector_key in ("Metals, Mining & Commodities", "Power, Utilities & Telecom", "Real Estate & Building Materials"):
        if debt is not None and ebitda is not None and float(ebitda.iloc[-1]) > 0:
            latest_cash = float(cash.iloc[-1]) if cash is not None else 0.0
            net_debt = float(debt.iloc[-1]) - latest_cash
            nd_ebitda = net_debt / float(ebitda.iloc[-1])
            limit = 2.0 if "Metals" in sector_key else 3.0
            add_check(20, nd_ebitda <= limit, "[Sector] Net Debt-to-EBITDA Solvency Buffer", f"Latest Net Debt/EBITDA: {nd_ebitda:.2f}x (Benchmark ceiling: <= {limit:.1f}x)")
        if isinstance(pe, (int, float)):
            healthy_pe = 6.0 <= pe <= 55.0
            add_check(15, healthy_pe, "[Sector] Valuation Multiple Range (Trailing P/E)", f"Trailing P/E: {pe:.1f}x (Benchmark range: 6x to 55x)")

    pct_score = round((score / max_score) * 100) if max_score > 0 else 0
    met_count = sum(1 for st, _, _ in checks if st == "MET")
    eval_count = sum(1 for st, _, _ in checks if st in ("MET", "FLAG"))

    if pct_score >= 75:
        profile_label = f"HIGH BENCHMARK ALIGNMENT ({met_count}/{eval_count} Historical Rules Met)"
        profile_code = "HIGH"
        summary = "Historical 3-year financial ratios meet at least 75% of the predefined quantitative sector benchmarks."
    elif pct_score >= 50:
        profile_label = f"PARTIAL BENCHMARK ALIGNMENT ({met_count}/{eval_count} Historical Rules Met)"
        profile_code = "PARTIAL"
        summary = "Historical 3-year financial ratios meet 50%–74% of the predefined quantitative sector benchmarks."
    else:
        profile_label = f"LOW BENCHMARK ALIGNMENT ({met_count}/{eval_count} Historical Rules Met)"
        profile_code = "LOW"
        summary = "Historical 3-year financial ratios meet fewer than 50% of the predefined quantitative sector benchmarks."

    years = data["years"]
    yr_rows = []
    metric_map = [
        ("Revenue", rev),
        ("Operating Profit (EBIT)", ebit),
        ("Net Profit (PAT)", pat),
        ("Operating Cash Flow (CFO)", cfo),
        ("Total Debt", debt),
        ("Shareholders' Equity", equity),
    ]
    for label, s in metric_map:
        if s is not None and not s.empty:
            vals = []
            for yr in years:
                matched = [float(v) for k, v in s.items() if (str(k.year) if hasattr(k, "year") else str(k)[:4]) == yr]
                if matched:
                    v = matched[0]
                    vals.append(f"₹{v/1e7:,.0f} Cr" if data.get("currency") == "INR" else f"{v/1e6:,.0f} M")
                else:
                    vals.append("-")
            yr_rows.append((label, vals))

    return {
        "profile_label": profile_label,
        "profile_code": profile_code,
        "summary": summary,
        "score": pct_score,
        "checks": checks,
        "years": years,
        "yr_rows": yr_rows,
    }


def resolve_stock_metadata(query: str):
    clean_q = query.strip().upper().replace(".NS", "").replace(".BO", "")
    if clean_q in KNOWN_STOCKS:
        name, sector = KNOWN_STOCKS[clean_q]
        return clean_q, name, sector
    for ticker, (name, sector) in KNOWN_STOCKS.items():
        if clean_q in name.upper():
            return ticker, f"{name} ({ticker})", sector
    return clean_q, clean_q, ""


def <div class="footer">Created by Amit Vats &bull; Stock FunBeat Quantitative Report &bull; Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}</div>(stock_label: str, sector_key: str, live_data: dict = None, eval_result: dict = None, forensics: dict = None, qtr_result: dict = None, manual_mcap_cr: float = None) -> str:
    data = SECTOR_FUNDAMENTALS[sector_key]
    mcap_val = live_data.get("marketCap") if live_data else (manual_mcap_cr * 1e7 if manual_mcap_cr else None)
    curr = live_data.get("currency", "INR") if live_data else "INR"
    cap_tier, cap_note = classify_market_cap(mcap_val, curr)

    metrics_html = "".join(
        f'<div class="metric-card"><div class="metric-title">{idx}. {m}</div><div class="metric-desc">{d}</div></div>'
        for idx, (m, d) in enumerate(data["metrics"], 1)
    )
    red_flags_html = "".join(f"<li><strong>{f}:</strong> {d}</li>" for f, d in UNIVERSAL_RED_FLAGS)

    cap_badge_html = f'<span class="badge badge-cap">{cap_tier}</span>' if mcap_val else ""
    cap_note_html = f'<div class="cap-note"><strong>Size-Tier Analytical Focus:</strong> {cap_note}</div>' if cap_note else ""

    live_banner = ""
    if live_data:
        pe = f"{live_data['pe']:.2f}" if isinstance(live_data.get("pe"), (int, float)) else "N/A"
        pb = f"{live_data['pb']:.2f}" if isinstance(live_data.get("pb"), (int, float)) else "N/A"
        roe = f"{live_data['roe']*100:.1f}%" if isinstance(live_data.get("roe"), (int, float)) else "N/A"
        cmp = live_data.get("price")
        price = f"{curr} {cmp:,.2f}" if isinstance(cmp, (int, float)) else "N/A"
        inst_pct = f"{live_data['instPct']*100:.1f}%" if isinstance(live_data.get("instPct"), (int, float)) else "N/A"
        ins_pct = f"{live_data['insiderPct']*100:.1f}%" if isinstance(live_data.get("insiderPct"), (int, float)) else "N/A"

        live_banner = f"""
        <div class="snapshot">
            <div class="snapshot-metrics">
                <span><strong>Ticker:</strong> {live_data['symbol']}</span>
                <span><strong>Last Price:</strong> {price}</span>
                <span><strong>Trailing P/E:</strong> {pe}</span>
                <span><strong>P/B:</strong> {pb}</span>
                <span><strong>ROE:</strong> {roe}</span>
                <span><strong>Inst. Holding:</strong> {inst_pct}</span>
                <span><strong>Promoter/Insider:</strong> {ins_pct}</span>
            </div>
        </div>
        """

    score_section = ""
    if eval_result:
        p_code = eval_result["profile_code"]
        p_class = "profile-strong" if p_code == "HIGH" else ("profile-mod" if p_code == "PARTIAL" else "profile-weak")
        th_yrs = "".join(f"<th>FY {y}</th>" for y in eval_result["years"])
        tr_rows = "".join(
            f"<tr><td><strong>{lbl}</strong></td>" + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
            for lbl, vals in eval_result["yr_rows"]
        )
        score_section = f"""
        <div class="profile-box {p_class}">
            <div class="profile-header">
                <span class="profile-title">{eval_result['profile_label']}</span>
                <span class="profile-score">Benchmark Score: {eval_result['score']} / 100</span>
            </div>
            <p class="profile-summary">{eval_result['summary']}</p>
        </div>
        <h2>Pillar 1: Multi-Year Core Financial Statements</h2>
        <table class="fin-table"><thead><tr><th>Metric</th>{th_yrs}</tr></thead><tbody>{tr_rows}</tbody></table>
        """

    forensics_section = ""
    if forensics:
        th_yrs = "".join(f"<th>FY {y}</th>" for y in forensics["years"])
        val_cards_html = "".join(
            f'<div class="val-card"><span>{lbl}</span><strong>{val}</strong><small>{sub}</small></div>'
            for lbl, val, sub in forensics.get("valuation_cards", [])
        )
        f_rows_html = "".join(
            f"<tr><td><strong>{lbl}</strong></td>" + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
            for lbl, vals in forensics.get("forensic_rows", [])
        )
        dp_rows_html = "".join(
            f"<tr><td><strong>{lbl}</strong></td>" + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
            for lbl, vals in forensics.get("dupont_rows", [])
        )
        ins_html = ""
        for tag, msg in forensics.get("insights", []):
            cls = "ins-good" if tag in ("BENCHMARK MET", "EFFICIENCY DELTA") else ("ins-bad" if tag == "VARIANCE ALERT" else "ins-warn")
            ins_html += f'<div class="ins-item {cls}"><span class="ins-tag">{tag}</span><span>{msg}</span></div>'

        inc_badge = f'<span class="inc-badge">Incremental ROCE: {forensics["inc_roce"]:.1f}%</span>' if forensics.get("inc_roce") is not None else ""
        forensics_section = f"""
        <h2>Multi-Lens Valuation &amp; Cash Yield Matrix</h2>
        <div class="val-grid">{val_cards_html}</div>

        <h2>Deep Fundamental Forensics: Capital Efficiency, FCF &amp; Working Capital Cycle {inc_badge}</h2>
        <table class="fin-table"><thead><tr><th>Forensic Ratio / Cycle Metric</th>{th_yrs}</tr></thead><tbody>{f_rows_html}</tbody></table>

        <h2>5-Step DuPont ROE Decomposition (Drivers of Return on Equity)</h2>
        <table class="fin-table"><thead><tr><th>DuPont Driver</th>{th_yrs}</tr></thead><tbody>{dp_rows_html}</tbody></table>

        {"<h2>Long-Term Accounting Observations</h2><div class='ins-box'>" + ins_html + "</div>" if ins_html else ""}
        """

    scorecard_section = ""
    if eval_result:
        checks_html = "".join(
            f'<div class="check-row"><span class="pill pill-{st.lower()}">{st}</span><div><strong>{title}:</strong> {detail}</div></div>'
            for st, title, detail in eval_result["checks"]
        )
        scorecard_section = f"""
        <h2>Quantitative Sector Benchmark Checklist</h2>
        <div class="scorecard">{checks_html}</div>
        """

    quarterly_section = ""
    if qtr_result:
        q_th = "".join(f"<th>{ql}</th>" for ql in qtr_result["q_labels"])
        q_tr = "".join(
            f"<tr><td><strong>{lbl}</strong></td>" + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
            for lbl, vals in qtr_result["q_rows"]
        )
        yoy_r = f"{qtr_result['yoy_rev_q']:+.1f}%" if qtr_result.get("yoy_rev_q") is not None else "N/A"
        yoy_o = f"{qtr_result['yoy_op_q']:+.1f}%" if qtr_result.get("yoy_op_q") is not None else "N/A"
        yoy_p = f"{qtr_result['yoy_pat_q']:+.1f}%" if qtr_result.get("yoy_pat_q") is not None else "N/A"
        qoq_r = f"{qtr_result['latest_qoq_rev']:+.1f}%" if qtr_result.get("latest_qoq_rev") is not None else "N/A"
        qoq_p = f"{qtr_result['latest_qoq_pat']:+.1f}%" if qtr_result.get("latest_qoq_pat") is not None else "N/A"

        ttm_html = ""
        if qtr_result.get("ttm_comparison"):
            ttm_rows = "".join(
                f"<tr><td><strong>{lbl}</strong></td><td>{ttm_v}</td><td>{fy_v}</td><td class='{'pos-txt' if '+' in d_v else 'neg-txt'}'><strong>{d_v}</strong></td></tr>"
                for lbl, ttm_v, fy_v, d_v in qtr_result["ttm_comparison"]
            )
            ttm_html = f"""
            <h2>Trailing-12-Month (TTM) Run-Rate vs. Prior Full Fiscal Year</h2>
            <table class="fin-table">
                <thead><tr><th>Metric</th><th>TTM Run-Rate</th><th>Last Full FY</th><th>Run-Rate Delta</th></tr></thead>
                <tbody>{ttm_rows}</tbody>
            </table>
            """

        qsig_html = ""
        if qtr_result.get("qtr_signals"):
            s_items = "".join(
                f'<div class="ins-item {"ins-good" if tag in ("MARGIN EXPANSION", "OPERATING LEVERAGE", "GROSS MARGIN +BPS") else "ins-warn"}"><span class="ins-tag">{tag}</span><span>{msg}</span></div>'
                for tag, msg in qtr_result["qtr_signals"]
            )
            qsig_html = f"<h2>Quarterly Margin &amp; Operating Leverage Observations</h2><div class='ins-box'>{s_items}</div>"

        forecast_html = ""
        if qtr_result.get("forecast_table"):
            f_rows = ""
            for r in qtr_result["forecast_table"]:
                up_cls = "pos-txt" if r["base_variance"] >= 0 else "neg-txt"
                f_rows += (
                    f"<tr>"
                    f"<td><strong>{r['quarter']}</strong></td>"
                    f"<td>{r['proj_ttm_eps']}</td>"
                    f"<td>{curr} {r['low']:,.2f}</td>"
                    f"<td class='base-col'><strong>{curr} {r['base']:,.2f}</strong></td>"
                    f"<td>{curr} {r['high']:,.2f}</td>"
                    f"<td class='{up_cls}'><strong>{r['base_variance']:+.1f}%</strong></td>"
                    f"</tr>"
                )
            forecast_html = f"""
            <h2>4-Quarter EPS &amp; Multiple Sensitivity Calculator (Hypothetical Scenarios)</h2>
            <div class="model-note">{qtr_result['methodology_note']}</div>
            <table class="fin-table">
                <thead>
                    <tr>
                        <th>Horizon</th>
                        <th>Hypothetical TTM EPS</th>
                        <th>Low Growth (-8%)</th>
                        <th>Selected / Hist. Rate</th>
                        <th>High Growth (+8%)</th>
                        <th>Variance vs. CMP</th>
                    </tr>
                </thead>
                <tbody>{f_rows}</tbody>
            </table>
            """

        quarterly_section = f"""
        <h2>Pillar 2: Quarterly Financial Performance &amp; Margin Structure</h2>
        <div class="qtr-banner">
            <span class="qtr-tag">{qtr_result['momentum_tag']}</span>
            <span class="qtr-stats">
                <strong>Rev QoQ:</strong> {qoq_r} &bull;
                <strong>Rev YoY:</strong> {yoy_r} &bull;
                <strong>EBIT YoY:</strong> {yoy_o} &bull;
                <strong>PAT QoQ:</strong> {qoq_p} &bull;
                <strong>PAT YoY:</strong> {yoy_p}
            </span>
        </div>
        <table class="fin-table"><thead><tr><th>Quarterly Metric</th>{q_th}</tr></thead><tbody>{q_tr}</tbody></table>
        {ttm_html}
        {qsig_html}
        {forecast_html}
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f4f6f9; color: #1e293b; margin: 0; padding: 14px; }}
    .container {{ max-width: 980px; margin: auto; background: #ffffff; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.06); overflow: hidden; }}
    .header {{ background: #0f172a; color: #ffffff; padding: 22px 28px; }}
    .brand-bar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px solid #1e293b; }}
    .brand-name {{ font-size: 16px; font-weight: 800; letter-spacing: 0.6px; color: #38bdf8; }}
    .brand-tag {{ font-size: 11.5px; color: #94a3b8; }}
    .badge {{ display: inline-block; background: #2563eb; color: #fff; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; text-transform: uppercase; margin-right: 8px; }}
    .badge-cap {{ background: #7c3aed; }}
    h1 {{ margin: 10px 0 6px; font-size: 23px; }}
    .desc {{ color: #cbd5e1; font-size: 13.5px; line-height: 1.5; margin: 0; }}
    .snapshot {{ background: #eff6ff; padding: 12px 28px; border-bottom: 1px solid #dbeafe; font-size: 13px; color: #1e40af; }}
    .snapshot-metrics {{ display: flex; flex-wrap: wrap; gap: 16px; }}
    .cap-note {{ background: #f5f3ff; border-left: 4px solid #7c3aed; padding: 10px 16px; margin-bottom: 18px; border-radius: 6px; font-size: 13.5px; color: #4c1d95; }}
    .content {{ padding: 24px 28px; }}
    .val-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr)); gap: 10px; margin-bottom: 22px; }}
    .val-card {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 11px 12px; }}
    .val-card span {{ display: block; font-size: 11px; text-transform: uppercase; color: #64748b; font-weight: 700; }}
    .val-card strong {{ display: block; font-size: 16px; color: #0f172a; margin: 3px 0; }}
    .val-card small {{ display: block; font-size: 11px; color: #475569; }}
    .inc-badge {{ float: right; font-size: 12px; background: #e0f2fe; color: #0369a1; padding: 3px 10px; border-radius: 999px; }}
    .ins-box {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 22px; }}
    .ins-item {{ display: flex; align-items: flex-start; gap: 10px; padding: 10px 14px; border-radius: 8px; font-size: 13.5px; line-height: 1.45; }}
    .ins-good {{ background: #ecfdf5; border: 1px solid #a7f3d0; color: #065f46; }}
    .ins-warn {{ background: #fffbeb; border: 1px solid #fde68a; color: #92400e; }}
    .ins-bad {{ background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; }}
    .ins-tag {{ font-size: 10.5px; font-weight: 800; padding: 2px 7px; border-radius: 4px; background: rgba(255,255,255,0.75); white-space: nowrap; }}
    .profile-box {{ padding: 18px 20px; border-radius: 10px; margin-bottom: 24px; border-left: 6px solid; }}
    .profile-strong {{ background: #ecfdf5; border-color: #10b981; color: #065f46; }}
    .profile-mod {{ background: #fffbeb; border-color: #f59e0b; color: #92400e; }}
    .profile-weak {{ background: #fef2f2; border-color: #ef4444; color: #991b1b; }}
    .profile-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
    .profile-title {{ font-size: 16.5px; font-weight: 800; }}
    .profile-score {{ font-weight: 700; font-size: 13.5px; background: rgba(255,255,255,0.7); padding: 4px 10px; border-radius: 6px; }}
    .profile-summary {{ margin: 0; font-size: 13.5px; line-height: 1.45; }}
    .qtr-banner {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; background: #f0f9ff; border: 1px solid #bae6fd; padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; font-size: 13px; color: #0369a1; }}
    .qtr-tag {{ font-weight: 800; font-size: 11.5px; background: #0284c7; color: #fff; padding: 3px 10px; border-radius: 999px; }}
    .model-note {{ background: #f8fafc; border-left: 4px solid #0284c7; padding: 9px 14px; border-radius: 6px; font-size: 12.5px; color: #334155; margin-bottom: 12px; }}
    .base-col {{ background: #f0f9ff; color: #0f172a; }}
    .pos-txt {{ color: #15803d; }}
    .neg-txt {{ color: #b91c1c; }}
    .fin-table {{ width: 100%; border-collapse: collapse; margin-bottom: 24px; font-size: 13.5px; }}
    .fin-table th {{ background: #f1f5f9; text-align: right; padding: 10px 12px; border-bottom: 2px solid #cbd5e1; color: #334155; }}
    .fin-table th:first-child, .fin-table td:first-child {{ text-align: left; }}
    .fin-table td {{ padding: 9px 12px; border-bottom: 1px solid #e2e8f0; text-align: right; }}
    .check-row {{ display: flex; align-items: flex-start; gap: 10px; padding: 8px 0; border-bottom: 1px dashed #e2e8f0; font-size: 14px; }}
    .pill {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; min-width: 42px; text-align: center; }}
    .pill-met {{ background: #dcfce7; color: #166534; }}
    .pill-flag {{ background: #fee2e2; color: #991b1b; }}
    .pill-n\/a {{ background: #e2e8f0; color: #475569; }}
    .anchor-box {{ background: #f0fdf4; border-left: 4px solid #16a34a; padding: 14px 18px; border-radius: 6px; margin-bottom: 24px; margin-top: 16px; }}
    .anchor-box strong {{ color: #15803d; display: block; font-size: 12px; text-transform: uppercase; margin-bottom: 4px; }}
    h2 {{ font-size: 16px; color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; margin-top: 22px; }}
    .metric-card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px 16px; margin-bottom: 12px; }}
    .metric-title {{ font-weight: 700; color: #0f172a; font-size: 15px; margin-bottom: 4px; }}
    .metric-desc {{ color: #475569; font-size: 14px; line-height: 1.45; }}
    .red-flags {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px 20px; margin-top: 24px; }}
    .red-flags h3 {{ margin: 0 0 10px; color: #0f172a; font-size: 15px; }}
    .red-flags ul {{ margin: 0; padding-left: 20px; color: #334155; font-size: 14px; line-height: 1.6; }}
    .disclaimer-bar {{ background: #f1f5f9; border-top: 1px solid #e2e8f0; padding: 14px 28px; font-size: 11.5px; color: #64748b; line-height: 1.5; }}
    .footer {{ text-align: right; font-size: 12px; color: #94a3b8; padding: 10px 28px 18px; background: #f1f5f9; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <div class="brand-bar">
            <span class="brand-name">STOCK FUNBEAT</span>
            <span class="brand-tag">Objective Financial Forensics &amp; Quantitative Ratio Calculator</span>
        </div>
        <div><span class="badge">{sector_key}</span>{cap_badge_html}</div>
        <h1>{stock_label}</h1>
        <p class="desc">{data['description']}</p>
    </div>
    {live_banner}
    <div class="content">
        {cap_note_html}
        {score_section}
        {forensics_section}
        {scorecard_section}
        {quarterly_section}
        <div class="anchor-box">
            <strong>Primary Sector Valuation Anchor</strong>
            {data['valuation_anchor']}
        </div>
        <h2>Sector-Specific Fundamental Benchmarks</h2>
        {metrics_html}
        <div class="red-flags">
            <h3>Universal Financial Hygiene Checklist</h3>
            <ul>{red_flags_html}</ul>
        </div>
    </div>
    <div class="disclaimer-bar"><strong>Disclaimer:</strong> {DISCLAIMER_TEXT}</div>
    <div class="footer">Stock FunBeat Quantitative Report &bull; Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}</div>
</div>
</body>
</html>
"""
