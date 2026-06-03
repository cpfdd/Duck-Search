(function () {
  var API_BASE = (window.DUCK_API_BASE || "http://127.0.0.1:8000").replace(/\/$/, "");
  var POINT_TYPE_LABELS = {
    duck_origin: "事件起点",
    duck_sighting: "目击线索",
    suspected_area: "疑似区域",
    recovery_progress: "回收进展",
    public_report: "公众上报"
  };
  var STATUS_LABELS = {
    verified: "已核验",
    unverified: "待核验",
    disputed: "存疑",
    false: "已排除"
  };
  var LEGACY_SOURCE_URLS = {
    "https://example.com/news/recovery-progress": "https://www.news.cn/politics/20260531/ee86b197bf3942cba6358df4f5a78ffd/c.html",
    "https://example.com/news/chizhou-single-duck": "https://m.sohu.com/a/1029571944_121284943",
    "https://example.com/news/happy-bay-sighting": "https://news.china.com/socialgd/10000169/20260601/49525063.html",
    "https://example.com/analysis/backwater-zone": "https://hb.ifeng.com/c/8tWjg7Wi3z5",
    "https://example.com/analysis/reedbed-priority": "https://hb.ifeng.com/c/8tWjg7Wi3z5",
    "https://example.com/news/duck-origin": "https://www.news.cn/politics/20260531/ee86b197bf3942cba6358df4f5a78ffd/c.html"
  };

  function fetchJson(path, init) {
    return fetch(API_BASE + path, init).then(function (response) {
      if (!response.ok) {
        return response.json().catch(function () { return null; }).then(function (payload) {
          throw new Error(payload && payload.detail ? payload.detail : "请求失败：" + response.status);
        });
      }
      return response.json();
    });
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function formatDate(value) {
    var date = new Date(value);
    if (Number.isNaN(date.getTime())) return value || "";
    return date.toLocaleString("zh-CN", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });
  }

  function pointCategory(point) {
    if (point.point_type === "suspected_area") return "high";
    if (point.status === "verified" || point.point_type === "duck_origin" || point.point_type === "recovery_progress") {
      return "found";
    }
    return "mid";
  }

  function pointColor(point) {
    if (point.point_type === "duck_origin") return "#D85A30";
    if (point.point_type === "suspected_area") return "#1D9E75";
    if (point.status === "verified" || point.point_type === "recovery_progress") return "#EF9F27";
    return "#7F77DD";
  }

  function sourceHtml(point) {
    if (!point.news || !point.news.length) return "暂无新闻来源";
    return point.news.map(function (item) {
      var label = escapeHtml(item.source_name || "新闻来源");
      var url = validSourceUrl(item.url);
      if (!url) return label;
      url = escapeHtml(url);
      return '<a href="' + url + '" target="_blank" rel="noopener">' + label + "</a>";
    }).join(" · ");
  }

  function validSourceUrl(value) {
    var url = String(value || "").trim();
    if (!url || url === "#") return "";
    if (LEGACY_SOURCE_URLS[url]) return LEGACY_SOURCE_URLS[url];
    if (/^https?:\/\/example\.com(?:\/|$)/i.test(url)) return "";
    if (!/^https?:\/\//i.test(url)) return "";
    return url;
  }

  function popupHtml(point) {
    return [
      "<b>" + escapeHtml(point.title) + "</b>",
      escapeHtml(point.description),
      "<br><b>状态</b>：" + escapeHtml(STATUS_LABELS[point.status] || point.status || "待处理"),
      "<br><b>类型</b>：" + escapeHtml(POINT_TYPE_LABELS[point.point_type] || point.point_type || "线索"),
      "<br><b>位置</b>：" + escapeHtml(point.location_text || point.title),
      "<br><b>来源</b>：" + sourceHtml(point),
      "<br><small>北纬" + Number(point.latitude).toFixed(5) + "° 东经" + Number(point.longitude).toFixed(5) + "°</small>"
    ].join("<br>");
  }

  function resetMapLayers() {
    if (typeof map === "undefined" || typeof mapLayers === "undefined") return false;
    ["found", "high", "mid"].forEach(function (key) {
      mapLayers[key].forEach(function (layer) {
        try { map.removeLayer(layer); } catch (error) {}
      });
      mapLayers[key] = [];
    });
    return true;
  }

  function renderPoint(point, bounds) {
    var category = pointCategory(point);
    var color = pointColor(point);
    var coords = [Number(point.latitude), Number(point.longitude)];
    var time = formatDate(point.event_time);
    var markerSize = point.status === "verified" ? 28 : 22;

    if (category === "high" || category === "mid") {
      var radius = category === "high" ? 520 : 360;
      addL(category, bindMapInfo(
        L.circle(coords, {
          radius: radius,
          color: color,
          fillColor: color,
          fillOpacity: category === "high" ? 0.13 : 0.1,
          weight: category === "high" ? 1.5 : 1,
          opacity: category === "high" ? 0.7 : 0.55,
          dashArray: category === "mid" ? "5,4" : null
        }),
        time,
        point.title,
        popupHtml(point)
      ));
      addL(category, bindMapInfo(L.marker(coords, { icon: dIcon(color, category === "high" ? 11 : 9) }), time, point.title, popupHtml(point)));
    } else {
      addL(category, bindMapInfo(L.marker(coords, { icon: pIcon(color, markerSize) }), time, point.title, popupHtml(point)));
    }
    bounds.push(coords);
  }

  function renderMapPanels(points) {
    var panels = document.querySelectorAll(".map-panel .mpanel");
    if (panels.length < 3) return;
    var groups = {
      found: points.filter(function (point) { return pointCategory(point) === "found"; }),
      high: points.filter(function (point) { return pointCategory(point) === "high"; }),
      mid: points.filter(function (point) { return pointCategory(point) === "mid"; })
    };
    panels[0].innerHTML = panelHtml("📍 已确认 / 已发布点位", groups.found);
    panels[1].innerHTML = panelHtml("🟢 高概率聚集区", groups.high);
    panels[2].innerHTML = panelHtml("🔵 待核验 / 补充线索", groups.mid) +
      '<div class="map-legend" style="margin-top:10px">' +
      '<div class="ml-row"><div class="ml-dot" style="background:#D85A30"></div>事件起点</div>' +
      '<div class="ml-row"><div class="ml-dot" style="background:#EF9F27"></div>已核验点位</div>' +
      '<div class="ml-row"><div class="ml-dot" style="background:#1D9E75"></div>疑似区域</div>' +
      '<div class="ml-row"><div class="ml-dot" style="background:#7F77DD"></div>待核验线索</div>' +
      '<div class="ml-row"><div class="ml-line" style="background:#2E7FCC"></div>主要水流方向</div>' +
      "</div>";
  }

  function panelHtml(title, points) {
    var body = points.length
      ? points.map(function (point) {
          return '<div class="zone-row"><div class="zdot" style="background:' + pointColor(point) + '"></div><div><div class="zname">' +
            escapeHtml(point.title) + '</div><div class="zdetail">' +
            escapeHtml(formatDate(point.event_time)) + " · " +
            escapeHtml(STATUS_LABELS[point.status] || point.status || "待处理") +
            "</div></div></div>";
        }).join("")
      : '<div class="zone-row"><div><div class="zdetail">暂无后台发布点位</div></div></div>';
    return "<h4>" + title + "</h4>" + body;
  }

  function renderBackendMap(points) {
    if (!resetMapLayers()) return;
    var bounds = [];
    points.forEach(function (point) {
      if (Number.isFinite(Number(point.latitude)) && Number.isFinite(Number(point.longitude))) {
        renderPoint(point, bounds);
      }
    });
    renderMapPanels(points);
    if (bounds.length) {
      map.fitBounds(bounds, { padding: [32, 32], maxZoom: 12 });
    }
  }

  function newsCategory(point, news) {
    var source = (news.source_name || "").toLowerCase();
    if (source.indexOf("新华社") >= 0 || source.indexOf("官方") >= 0) return "official";
    if (point.point_type === "recovery_progress" || point.point_type === "suspected_area") return "rescue";
    if (point.point_type === "public_report") return "social";
    return "story";
  }

  function newsStyle(cat) {
    if (cat === "official") return { tagText: "官方报道", tagColor: "#FAECE7", tagFg: "#993C1D", emoji: "🗞️" };
    if (cat === "rescue") return { tagText: "救援进展", tagColor: "#E6F1FB", tagFg: "#185FA5", emoji: "🌊" };
    if (cat === "social") return { tagText: "公众线索", tagColor: "#EEEDFE", tagFg: "#534AB7", emoji: "🦆" };
    return { tagText: "人物故事", tagColor: "#E4F7F0", tagFg: "#0F6E56", emoji: "📍" };
  }

  function buildNews(points) {
    var items = [];
    points.forEach(function (point) {
      (point.news || []).forEach(function (news) {
        var cat = newsCategory(point, news);
        var style = newsStyle(cat);
        var sourceUrl = validSourceUrl(news.url);
        items.push({
          emoji: style.emoji,
          source: news.source_name || "后台新闻",
          date: (news.published_at || point.event_time || "").slice(0, 10),
          cat: cat,
          title: point.title,
          excerpt: news.summary || point.description,
          url: sourceUrl,
          tagText: style.tagText,
          tagColor: style.tagColor,
          tagFg: style.tagFg,
          full: '<p>' + escapeHtml(news.summary || point.description) + '</p>' +
            '<p><span class="highlight">关联点位：</span>' + escapeHtml(point.title) + '</p>' +
            '<p>' + escapeHtml(point.description) + '</p>' +
            (sourceUrl ? '<p><a class="nc-btn source-link" href="' + escapeHtml(sourceUrl) + '" target="_blank" rel="noopener">查看新闻原文 ↗</a></p>' : "")
        });
      });
    });
    return items.sort(function (a, b) { return String(b.date).localeCompare(String(a.date)); });
  }

  function renderNews(points) {
    var grid = document.getElementById("news-grid");
    if (!grid) return;
    newsData = buildNews(points);
    grid.innerHTML = "";
    if (!newsData.length) {
      grid.innerHTML = '<div class="mpanel">后台暂无已发布新闻。</div>';
      return;
    }
    newsData.forEach(function (item, index) {
      var card = document.createElement("div");
      card.className = "nc";
      card.dataset.cat = item.cat;
      card.innerHTML = '<div class="nc-top"><span class="nc-emoji">' + item.emoji + '</span><span class="nc-source">' +
        escapeHtml(item.source) + '</span></div><div class="nc-body"><div class="nc-date">' +
        escapeHtml(item.date) + '</div><div class="nc-title">' + escapeHtml(item.title) +
        '</div><div class="nc-excerpt">' + escapeHtml(item.excerpt) +
        '</div><span class="nc-tag" style="background:' + item.tagColor + ';color:' + item.tagFg + '">' +
        item.tagText + '</span><div class="nc-links"><a class="nc-btn" href="#" onclick="openNews(' + index + ');return false">阅读详情 →</a>' +
        (item.url ? '<a class="nc-btn source-link" href="' + escapeHtml(item.url) + '" target="_blank" rel="noopener">查看原文 ↗</a>' : "") +
        '</div></div>';
      grid.appendChild(card);
    });
  }

  function setClueStatus(message, ok) {
    var status = document.getElementById("clue-status");
    if (!status) return;
    status.className = "clue-status show " + (ok ? "ok" : "err");
    status.textContent = message;
  }

  function toLocalDatetime(date) {
    var pad = function (value) { return String(value).padStart(2, "0"); };
    return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate()) +
      "T" + pad(date.getHours()) + ":" + pad(date.getMinutes());
  }

  function wireSubmissionForm() {
    var form = document.getElementById("clue-form");
    if (!form) return;
    var foundAt = form.elements.found_at;
    if (foundAt && !foundAt.value) foundAt.value = toLocalDatetime(new Date());

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var button = form.querySelector("button[type=submit]");
      if (button) {
        button.disabled = true;
        button.textContent = "提交中";
      }
      var payload = {
        title: form.elements.title.value.trim() || null,
        location_text: form.elements.location_text.value.trim(),
        found_at: new Date(form.elements.found_at.value).toISOString(),
        description: form.elements.description.value.trim(),
        image_url: form.elements.image_url.value.trim() || null,
        contact: form.elements.contact.value.trim() || null
      };

      fetchJson("/v1/sources/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }).then(function (result) {
        form.reset();
        if (foundAt) foundAt.value = toLocalDatetime(new Date());
        setClueStatus((result.message || "线索已提交，等待人工审核。") + " 编号：" + result.raw_id, true);
      }).catch(function (error) {
        setClueStatus(error.message || "提交失败，请稍后重试。", false);
      }).finally(function () {
        if (button) {
          button.disabled = false;
          button.textContent = "提交给后台审核";
        }
      });
    });
  }

  function bootBackendData() {
    fetchJson("/v1/duck/points").then(function (points) {
      renderBackendMap(points);
      renderNews(points);
    }).catch(function (error) {
      console.warn("Duck backend data unavailable, keeping static fallback.", error);
    });
  }

  wireSubmissionForm();
  bootBackendData();
})();
