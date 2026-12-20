# Hi, I’m Srivatsa Gorti

I build forecasting models and 3D simulations to explore supply chain decisions. I keep coming back to one question. **When does a better prediction actually change what we should buy or stock?**

[Portfolio](https://buildsrivatsa.qzz.io/) · [Inventory research](https://github.com/srivatsacool/ai-inventory-optimization) · [All repositories](https://github.com/srivatsacool?tab=repositories)

## Two supply chains you can explore

| [FORGE · Procurement simulator](https://github.com/srivatsacool/forge) | [M²Labo · Strawberry cold chain](https://github.com/srivatsacool/m2labo-ichigo-3d-supply-chain_v2) |
| --- | --- |
| [![3D factory floor in FORGE](https://raw.githubusercontent.com/srivatsacool/forge/main/docs/images/factory-3d.png)](https://github.com/srivatsacool/forge) | [![M²Labo digital twin showing the farm and distribution network](https://raw.githubusercontent.com/srivatsacool/m2labo-ichigo-3d-supply-chain_v2/main/docs/screenshots/01-overview-morning.jpg)](https://github.com/srivatsacool/m2labo-ichigo-3d-supply-chain_v2) |
| A bridge floods and steel prices jump 22%. Can you still deliver 100 pumps in five days with ₹2 lakh? Compare three purchasing plans side by side. | Follow strawberries from Igatpuri through the Andheri cold hub to Mumbai customers. Explore where QR scans record each handover. |

## Does a better forecast lower inventory costs?

In my [inventory study](https://github.com/srivatsacool/ai-inventory-optimization), I tested 28-day forecasts across 1,000 retail sales series using the same replenishment policy for every model.

The LSTM had the lowest mean absolute scaled error (MASE) on both datasets. On Store Item Demand, a simple moving average delivered **7.3% lower simulated inventory cost** than the LSTM. That’s why I track both forecast error and the cost of acting on a forecast.

## More applied work

- [Mumbai Vendor Demand Forecasting](https://github.com/srivatsacool/Mumbai-Vendor-Demand-Forecasting) — Explore how weather, traffic and nearby events affect hourly demand estimates for street food vendors.
- [Workforce Voice](https://github.com/srivatsacool/Workforce-Voice---Text-Analytics) — Use topic modelling to find recurring concerns in employee feedback.

**Tools I use** · Python, scikit-learn, XGBoost, Streamlit, React, Three.js and Cloudflare Workers
