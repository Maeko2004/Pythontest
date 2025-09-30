import streamlit as st
import math

# ========================
# Business Model Class
# ========================
class BusinessModel:
    def __init__(
        self,
        price_per_unit: float,
        qty: float,
        fixed_costs: float,
        variable_cost_per_unit: float,
        other_costs: float = 0.0,
        tax_rate: float = 0.0,
        initial_investment: float = 0.0,
        discount_rate: float = 0.1
    ):
        self.price = price_per_unit
        self.qty = qty
        self.fixed = fixed_costs
        self.var_per_unit = variable_cost_per_unit
        self.other = other_costs
        self.tax_rate = tax_rate
        self.initial_investment = initial_investment
        self.discount_rate = discount_rate

    def revenue(self): return self.price * self.qty
    def total_variable_cost(self): return self.var_per_unit * self.qty
    def total_cost(self): return self.fixed + self.total_variable_cost() + self.other
    def gross_profit(self): return self.revenue() - self.total_cost()

    def net_profit(self):
        gp = self.gross_profit()
        if gp <= 0: return gp
        return gp * (1 - self.tax_rate)

    def profit_margin(self):
        if self.revenue() == 0: return 0
        return self.net_profit() / self.revenue()

    def contribution_margin_per_unit(self): return self.price - self.var_per_unit

    def break_even_units(self):
        cm = self.contribution_margin_per_unit()
        if cm <= 0: return None
        return self.fixed / cm

    def break_even_revenue(self):
        bu = self.break_even_units()
        if bu is None: return None
        return bu * self.price

    def payback_period(self, annual_cashflows):
        cumulative = -self.initial_investment
        if cumulative >= 0: return 0
        for i, cf in enumerate(annual_cashflows, start=1):
            cumulative += cf
            if cumulative >= 0:
                prev_cum = cumulative - cf
                if cf == 0:
                    return float(i)
                fraction = (0 - prev_cum) / cf
                return (i - 1) + fraction
        return None

    @staticmethod
    def npv(rate, cashflows):
        return sum(cf / ((1 + rate) ** t) for t, cf in enumerate(cashflows))

    @staticmethod
    def irr(cashflows, guess=0.1, tol=1e-6, maxiter=200):
        def npv_and_deriv(r):
            npv = 0.0
            deriv = 0.0
            for t, cf in enumerate(cashflows):
                denom = (1 + r) ** t
                npv += cf / denom
                if t > 0:
                    deriv += -t * cf / ((1 + r) ** (t + 1))
            return npv, deriv

        r = guess
        for _ in range(maxiter):
            if r <= -0.999999: break
            npv, deriv = npv_and_deriv(r)
            if abs(npv) < tol: return r
            if deriv == 0: break
            r_next = r - npv / deriv
            if math.isfinite(r_next) and abs(r_next - r) < 1e-8:
                return r_next
            r = r_next

        # fallback bisection
        low, high = -0.9999, 1.0
        f_low = BusinessModel.npv(low, cashflows)
        f_high = BusinessModel.npv(high, cashflows)
        while f_low * f_high > 0 and high < 100:
            high *= 2
            f_high = BusinessModel.npv(high, cashflows)

        if f_low * f_high > 0: return None

        for _ in range(maxiter):
            mid = (low + high) / 2
            f_mid = BusinessModel.npv(mid, cashflows)
            if abs(f_mid) < tol: return mid
            if f_low * f_mid < 0:
                high, f_high = mid, f_mid
            else:
                low, f_low = mid, f_mid
        return None

# ========================
# Streamlit App
# ========================
st.title("📊 Business Finance Calculator")

st.sidebar.header("Input Parameters")

price = st.sidebar.number_input("Price per Unit", value=100000.0, step=1000.0)
qty = st.sidebar.number_input("Quantity Sold", value=50.0, step=1.0)
fixed = st.sidebar.number_input("Fixed Costs", value=1500000.0, step=100000.0)
var_unit = st.sidebar.number_input("Variable Cost per Unit", value=40000.0, step=1000.0)
other = st.sidebar.number_input("Other Costs", value=100000.0, step=10000.0)
tax = st.sidebar.slider("Tax Rate (%)", 0, 50, 10) / 100
investment = st.sidebar.number_input("Initial Investment", value=2000000.0, step=100000.0)
discount = st.sidebar.slider("Discount Rate (%)", 0, 30, 10) / 100

# Input cashflows
st.sidebar.subheader("Cashflows (annual)")
cashflows_str = st.sidebar.text_area(
    "Enter cashflows separated by commas",
    "-2000000, 400000, 500000, 600000, 700000"
)
cashflows = [float(x.strip()) for x in cashflows_str.split(",") if x.strip()]

# Create model
bm = BusinessModel(price, qty, fixed, var_unit, other, tax, investment, discount)

# --- Results ---
st.header("📈 Results")
col1, col2 = st.columns(2)

with col1:
    st.metric("Revenue", f"Rp {bm.revenue():,.0f}")
    st.metric("Total Cost", f"Rp {bm.total_cost():,.0f}")
    st.metric("Gross Profit", f"Rp {bm.gross_profit():,.0f}")
    st.metric("Net Profit", f"Rp {bm.net_profit():,.0f}")

with col2:
    st.metric("Profit Margin", f"{bm.profit_margin()*100:.2f}%")
    st.metric("Break-even Units", f"{bm.break_even_units():,.2f}" if bm.break_even_units() else "N/A")
    st.metric("Break-even Revenue", f"Rp {bm.break_even_revenue():,.0f}" if bm.break_even_revenue() else "N/A")

# --- NPV / IRR / Payback ---
st.subheader("💰 Investment Metrics")
npv_value = BusinessModel.npv(discount, cashflows)
irr_value = BusinessModel.irr(cashflows)
payback = bm.payback_period(cashflows[1:]) if len(cashflows) > 1 else None

st.write(f"**NPV (@ {discount*100:.1f}%):** Rp {npv_value:,.0f}")
st.write(f"**IRR:** {irr_value*100:.2f}%" if irr_value else "**IRR:** Not Found")
st.write(f"**Payback Period:** {payback:.2f} years" if payback else "**Payback Period:** Not Achieved")

# --- Scenario Analysis ---
st.subheader("📌 Scenario Analysis")
scenarios = {
    "Best Case": {"price": price*1.2, "qty": qty*1.2},
    "Likely Case": {},
    "Worst Case": {"price": price*0.9, "qty": qty*0.8, "var_per_unit": var_unit*1.1}
}

for name, overrides in scenarios.items():
    bm_s = BusinessModel(
        price_per_unit=overrides.get("price", price),
        qty=overrides.get("qty", qty),
        fixed_costs=overrides.get("fixed", fixed),
        variable_cost_per_unit=overrides.get("var_per_unit", var_unit),
        other_costs=overrides.get("other", other),
        tax_rate=overrides.get("tax_rate", tax),
        initial_investment=investment,
        discount_rate=discount
    )
    st.write(f"### {name}")
    st.write(f"- Revenue: Rp {bm_s.revenue():,.0f}")
    st.write(f"- Net Profit: Rp {bm_s.net_profit():,.0f}")
    st.write(f"- Break-even Units: {bm_s.break_even_units():,.2f}")