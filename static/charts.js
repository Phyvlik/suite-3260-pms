// CIS 3260 Group 12 - Vivek Patel and Michelle Chavez
// charts.js - draws the two small forecast charts on the dashboard.
// Extra skill: outside class - JavaScript and the Chart.js library.
//
// The numbers come from HotelFunctions.projectOccupancy and projectRevenue
// (through app.py), so this file only handles drawing. Colors are read from
// the CSS variables in style.css so the charts match the rest of the site.

(function () {
  var dataTag = document.getElementById("chart-data");
  // If Chart.js didn't load (no internet), the "Table" lists still work
  if (!dataTag || typeof Chart === "undefined") {
    return;
  }

  var data = JSON.parse(dataTag.textContent);
  var css = getComputedStyle(document.documentElement);
  function cssColor(name) {
    return css.getPropertyValue(name).trim();
  }

  var colors = {
    mark: cssColor("--chart"),
    markHover: cssColor("--chart-hover"),
    surface: cssColor("--surface"),
    grid: "#e7eaee",
    text: cssColor("--text"),
    quietText: cssColor("--text-3"),
    reference: cssColor("--vd")
  };

  Chart.defaults.font.family = cssColor("--font");
  Chart.defaults.font.size = 10;
  Chart.defaults.color = colors.quietText;

  function money(amount, decimals) {
    return "$" + amount.toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    });
  }

  // Small dark tooltip with the long date ("Sun, Dec 6") as its title
  function tooltip(labelText) {
    return {
      backgroundColor: colors.text,
      titleColor: colors.surface,
      bodyColor: colors.surface,
      titleFont: { weight: "600", size: 11 },
      bodyFont: { size: 11 },
      padding: 6,
      cornerRadius: 3,
      displayColors: false,
      caretSize: 4,
      callbacks: {
        title: function (items) { return data.fullLabels[items[0].dataIndex]; },
        label: labelText
      }
    };
  }

  var xAxis = {
    grid: { display: false },
    border: { color: colors.grid },
    ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 5, padding: 2 }
  };

  // Thin dashed line at 80% where high-demand pricing starts
  var thresholdLine = {
    id: "thresholdLine",
    afterDatasetsDraw: function (chart) {
      var y = chart.scales.y.getPixelForValue(data.busyPercent);
      var area = chart.chartArea;
      var ctx = chart.ctx;
      ctx.save();
      ctx.strokeStyle = colors.reference;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(area.left, y);
      ctx.lineTo(area.right, y);
      ctx.stroke();
      ctx.restore();
    }
  };

  // Vertical line at the hovered night
  var crosshair = {
    id: "crosshair",
    afterDatasetsDraw: function (chart) {
      var active = chart.tooltip && chart.tooltip.getActiveElements();
      if (!active || active.length === 0) {
        return;
      }
      var x = active[0].element.x;
      var ctx = chart.ctx;
      ctx.save();
      ctx.strokeStyle = colors.quietText;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, chart.chartArea.top);
      ctx.lineTo(x, chart.chartArea.bottom);
      ctx.stroke();
      ctx.restore();
    }
  };

  var common = {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "index", intersect: false }
  };

  // ---------- Occupancy forecast: one 2px line, 0-100% ----------
  new Chart(document.getElementById("occupancyChart"), {
    type: "line",
    data: {
      labels: data.labels,
      datasets: [{
        data: data.occupancy,
        borderColor: colors.mark,
        borderWidth: 2,
        tension: 0,
        pointRadius: 0,
        pointHitRadius: 10,
        pointHoverRadius: 4,
        pointHoverBackgroundColor: colors.mark,
        pointHoverBorderColor: colors.surface,
        pointHoverBorderWidth: 2,
        fill: false
      }]
    },
    options: Object.assign({}, common, {
      scales: {
        x: xAxis,
        y: {
          min: 0,
          max: 100,
          border: { display: false },
          grid: { color: colors.grid, drawTicks: false },
          ticks: { stepSize: 50, padding: 4, callback: function (v) { return v + "%"; } }
        }
      },
      plugins: {
        legend: { display: false },
        tooltip: tooltip(function (item) {
          return item.parsed.y + "% booked (high-demand rate above " + data.busyPercent + "%)";
        })
      }
    }),
    plugins: [thresholdLine, crosshair]
  });

  // ---------- Revenue forecast: thin bars ----------
  new Chart(document.getElementById("revenueChart"), {
    type: "bar",
    data: {
      labels: data.labels,
      datasets: [{
        data: data.revenue,
        backgroundColor: colors.mark,
        hoverBackgroundColor: colors.markHover,
        borderRadius: 2,
        borderSkipped: "start",
        barPercentage: 0.7,
        categoryPercentage: 0.9
      }]
    },
    options: Object.assign({}, common, {
      scales: {
        x: xAxis,
        y: {
          beginAtZero: true,
          border: { display: false },
          grid: { color: colors.grid, drawTicks: false },
          ticks: { maxTicksLimit: 3, padding: 4, callback: function (v) { return money(v, 0); } }
        }
      },
      plugins: {
        legend: { display: false },
        tooltip: tooltip(function (item) { return money(item.parsed.y, 2) + " room revenue booked"; })
      }
    })
  });
})();
