let chart = null;

async function getPrediction() {
    const ticker = document.getElementById("ticker").value;
    const estimators = document.getElementById("estimators").value;
    const loader = document.getElementById("loader");
    const resultBox = document.getElementById("resultBox")

    loader.classList.remove("hidden");
    resultBox.classList.remove("hidden");

    try{
        const response = await fetch("http://127.0.0.1:8000/api/predict?ticker=${ticker}&estimators=${estimators}");
        const data = await response.json();

        if(!response.ok) throw new Error(data.detail || "Analysis error.");

        document.getElementById("curr-price").innerText = "$${data.current_price}";
        document.getElementById("pred-price").innerText = "$${data.predicted_price}";

        const recEl = document.getElementById("recommendation");
        recEl.innerText = data.recomendation;
        
        if (data.recommendation.includes("Buy")) {
            recEl.className = "text-2xl font-black mt-1 block text-emerald-400";
        } else if (data.recommendation.includes("Sell")) {
            recEl.className = "text-2xl font-black mt-1 block text-rose-500";
        } else {
            recEl.className = "text-2xl font-black mt-1 block text-amber-400";
        }

        document.getElementById("reason").innerText = data.reason;

        updateChart(data.chart_dates, data.chart_prices, data.ticker);
        resultBox.classList.remove("hidden")
    } catch (e){
        alert(e.message);
    } finally {
        loader.classList.add("hidden");
    }
}

function updateChart(labels, data, ticker){
    const ctx = document.getElementById("stockChart").getContxt("2d");

    if(chart) chart.destroy();

    chart = new Chart(ctx,{
        type : "line",
        data : {
            labels : labels,
            datasets : [{
                label : "Price history of ${ticker} (Last 30 days)",
                data : data,
                borderColor : "#10b981",
                backgroundColor : "rgba(16, 185, 129, 0.1)",
                borderWidth : 2,
                fill : true,
                tension : 0.1
            }]
        },
        options : {
            responsive : true,
            scales : {
                x : {grid : {color : "#374151"}, ticks : {color : "#9ca3af"}},
                y : {grid : {color : "#374151"}, ticks : {color : "#9ca3af"}}
            },
            plugins : {legend : {labels : {color : "#f3f4f6"}}}
        }
    });
}