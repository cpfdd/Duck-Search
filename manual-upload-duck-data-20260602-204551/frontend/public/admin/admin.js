(function () {
  var API_BASE = (localStorage.getItem("duckAdminApiBase") || "http://127.0.0.1:8000").replace(/\/$/, "");
  var TOKEN_KEY = "duck-search-admin-token";
  var DEFAULT_CENTER = { latitude: 30.67, longitude: 114.42 };
  var state = {
    token: sessionStorage.getItem(TOKEN_KEY) || "",
    points: [],
    submissions: [],
    selectedPointId: null,
    selectedSubmissionId: null,
    sourceRawId: null,
    map: null,
    layer: null
  };

  var $ = function (id) { return document.getElementById(id); };
  var form = $("point-form");

  function api(path, init) {
    init = init || {};
    var headers = Object.assign({}, init.headers || {}, state.token ? { Authorization: "Bearer " + state.token } : {});
    return fetch(API_BASE + path, Object.assign({}, init, { headers: headers })).then(function (response) {
      if (!response.ok) {
        return response.json().catch(function () { return null; }).then(function (payload) {
          throw new Error(payload && payload.detail ? payload.detail : "请求失败：" + response.status);
        });
      }
      return response.json();
    });
  }

  function showMessage(message, ok) {
    var box = $("global-msg");
    box.className = "msg show " + (ok ? "ok" : "err");
    box.textContent = message;
    window.clearTimeout(showMessage.timer);
    showMessage.timer = window.setTimeout(function () { box.className = "msg"; }, 4800);
  }

  function toLocalDatetime(value) {
    var date = value ? new Date(value) : new Date();
    if (Number.isNaN(date.getTime())) date = new Date();
    var pad = function (item) { return String(item).padStart(2, "0"); };
    return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate()) + "T" +
      pad(date.getHours()) + ":" + pad(date.getMinutes());
  }

  function fromLocalDatetime(value) {
    var date = new Date(value);
    return Number.isNaN(date.getTime()) ? new Date().toISOString() : date.toISOString();
  }

  function formatTime(value) {
    var date = new Date(value);
    if (Number.isNaN(date.getTime())) return value || "";
    return date.toLocaleString("zh-CN", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function authHeaders() {
    return { "Content-Type": "application/json", Authorization: "Bearer " + state.token };
  }

  function verifyLogin(token) {
    state.token = token.trim();
    return api("/v1/duck/admin/session").then(function () {
      sessionStorage.setItem(TOKEN_KEY, state.token);
      $("login-panel").hidden = true;
      $("admin-page").hidden = false;
      $("top-actions").hidden = false;
      initMap();
      return refreshAll();
    });
  }

  function refreshAll() {
    return Promise.all([
      api("/v1/duck/admin/points"),
      api("/v1/duck/admin/submissions")
    ]).then(function (results) {
      state.points = results[0];
      state.submissions = results[1];
      renderPoints();
      renderSubmissions();
      if (!state.selectedPointId && state.points.length) selectPoint(state.points[0].point_id);
      drawMap();
      showMessage("后台数据已刷新。", true);
    });
  }

  function renderPoints() {
    var filter = $("point-filter").value;
    var points = state.points.filter(function (point) { return filter === "all" || point.visibility === filter; });
    $("point-count").textContent = state.points.length + " 条";
    $("point-list").innerHTML = points.length ? "" : '<div class="empty">当前筛选下暂无点位。</div>';
    points.forEach(function (point) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "item" + (point.point_id === state.selectedPointId ? " active" : "");
      button.innerHTML = "<strong>" + escapeHtml(point.title) + "</strong><small>" +
        escapeHtml(formatTime(point.event_time)) + " · " + escapeHtml(point.status) +
        '</small><span class="badge ' + point.visibility + '">' + visibilityLabel(point.visibility) + "</span>";
      button.addEventListener("click", function () { selectPoint(point.point_id); });
      $("point-list").appendChild(button);
    });
  }

  function renderSubmissions() {
    $("submission-count").textContent = state.submissions.length + " 条";
    $("submission-list").innerHTML = state.submissions.length ? "" : '<div class="empty">暂无公众投稿。</div>';
    state.submissions.forEach(function (submission) {
      var status = submission.raw_metadata.review_status || "pending_review";
      var button = document.createElement("button");
      button.type = "button";
      button.className = "item" + (submission.raw_id === state.selectedSubmissionId ? " active" : "");
      button.innerHTML = "<strong>" + escapeHtml(submission.title || submission.raw_id) + "</strong><small>" +
        escapeHtml(submission.raw_metadata.location_text || "未填写地点") + " · " +
        escapeHtml(formatTime(submission.published_at || submission.crawled_at)) +
        '</small><span class="badge ' + status + '">' + reviewLabel(status) + "</span>";
      button.addEventListener("click", function () { selectSubmission(submission.raw_id); });
      $("submission-list").appendChild(button);
    });
  }

  function visibilityLabel(value) {
    return { published: "已发布", draft: "草稿", hidden: "隐藏" }[value] || value;
  }

  function reviewLabel(value) {
    return { pending_review: "待审核", converted: "已转点位", rejected: "已驳回", processed: "已处理" }[value] || value;
  }

  function selectPoint(pointId) {
    var point = state.points.find(function (item) { return item.point_id === pointId; });
    if (!point) return;
    state.selectedPointId = pointId;
    state.sourceRawId = null;
    setFormFromPoint(point);
    renderPoints();
    drawMap();
  }

  function selectSubmission(rawId) {
    var submission = state.submissions.find(function (item) { return item.raw_id === rawId; });
    if (!submission) return;
    state.selectedSubmissionId = rawId;
    $("load-submission-btn").disabled = false;
    $("process-submission-btn").disabled = false;
    $("reject-submission-btn").disabled = false;
    $("submission-detail").innerHTML = submissionDetailHtml(submission);
    renderSubmissions();
  }

  function submissionDetailHtml(submission) {
    return "<b>投稿编号：</b>" + escapeHtml(submission.raw_id) + "\n" +
      "<b>状态：</b>" + escapeHtml(reviewLabel(submission.raw_metadata.review_status || "pending_review")) + "\n" +
      "<b>地点：</b>" + escapeHtml(submission.raw_metadata.location_text || "") + "\n" +
      "<b>时间：</b>" + escapeHtml(formatTime(submission.published_at || submission.crawled_at)) + "\n" +
      "<b>联系方式：</b>" + escapeHtml(submission.raw_metadata.contact || "未填写") + "\n\n" +
      escapeHtml(submission.body || "");
  }

  function newPoint() {
    state.selectedPointId = null;
    state.sourceRawId = null;
    setFormValues(emptyForm());
    setNewsValues([emptyNewsItem()]);
    $("form-title").textContent = "新增点位";
    $("form-source-note").textContent = "直接创建，保存后进入后台点位列表";
    renderPoints();
    drawMap();
  }

  function emptyForm() {
    var now = new Date().toISOString();
    return {
      title: "",
      description: "",
      latitude: String(DEFAULT_CENTER.latitude),
      longitude: String(DEFAULT_CENTER.longitude),
      status: "unverified",
      visibility: "draft",
      event_time: toLocalDatetime(now),
      location_text: "",
      point_type: "public_report"
    };
  }

  function emptyNewsItem(now) {
    var value = now || new Date().toISOString();
    return {
      source_name: "公众线索提交",
      url: "",
      published_at: toLocalDatetime(value),
      summary: ""
    };
  }

  function setFormFromPoint(point) {
    setFormValues({
      title: point.title,
      description: point.description,
      latitude: String(point.latitude),
      longitude: String(point.longitude),
      status: point.status,
      visibility: point.visibility,
      event_time: toLocalDatetime(point.event_time),
      location_text: point.location_text || "",
      point_type: point.point_type
    });
    setNewsValues(point.news && point.news.length ? point.news : [{
      source_name: "后台编辑",
      url: "",
      published_at: point.event_time,
      summary: point.description
    }]);
    $("form-title").textContent = "编辑点位";
    $("form-source-note").textContent = point.point_id;
  }

  function setFormValues(values) {
    Object.keys(values).forEach(function (key) {
      if (form.elements[key]) form.elements[key].value = values[key] == null ? "" : values[key];
    });
  }

  function fieldLabel(labelText, fieldName, value, options) {
    options = options || {};
    var label = document.createElement("label");
    label.textContent = labelText;
    var control = document.createElement(options.multiline ? "textarea" : "input");
    control.dataset.newsField = fieldName;
    control.value = value == null ? "" : value;
    if (options.type) control.type = options.type;
    if (options.maxLength) control.maxLength = options.maxLength;
    if (options.required) control.required = true;
    if (options.multiline) {
      label.className = "wide";
      control.rows = 3;
    }
    label.appendChild(control);
    return label;
  }

  function refreshNewsIndexes() {
    Array.prototype.slice.call($("news-list").querySelectorAll(".news-item")).forEach(function (card, index) {
      var title = card.querySelector("[data-news-title]");
      var removeButton = card.querySelector("[data-news-remove]");
      if (title) title.textContent = "新闻 " + (index + 1);
      if (removeButton) removeButton.disabled = $("news-list").querySelectorAll(".news-item").length <= 1;
    });
  }

  function addNewsEditor(news) {
    var item = news || emptyNewsItem();
    var card = document.createElement("div");
    card.className = "news-item";
    card.dataset.newsId = item.news_id || "";

    var head = document.createElement("div");
    head.className = "news-item-head";
    var title = document.createElement("h3");
    title.dataset.newsTitle = "true";
    var removeButton = document.createElement("button");
    removeButton.type = "button";
    removeButton.className = "btn ghost";
    removeButton.dataset.newsRemove = "true";
    removeButton.textContent = "删除";
    removeButton.addEventListener("click", function () {
      if ($("news-list").querySelectorAll(".news-item").length <= 1) return;
      card.remove();
      refreshNewsIndexes();
    });
    head.appendChild(title);
    head.appendChild(removeButton);

    var grid = document.createElement("div");
    grid.className = "form-grid";
    grid.appendChild(fieldLabel("新闻来源", "source_name", item.source_name, { required: true, maxLength: 160 }));
    grid.appendChild(fieldLabel("新闻链接", "url", item.url, { required: true, maxLength: 1000 }));
    grid.appendChild(fieldLabel("新闻时间", "published_at", toLocalDatetime(item.published_at), { required: true, type: "datetime-local" }));
    grid.appendChild(fieldLabel("新闻摘要", "summary", item.summary, { required: true, maxLength: 3000, multiline: true }));

    card.appendChild(head);
    card.appendChild(grid);
    $("news-list").appendChild(card);
    refreshNewsIndexes();
  }

  function setNewsValues(newsItems) {
    $("news-list").innerHTML = "";
    (newsItems && newsItems.length ? newsItems : [emptyNewsItem()]).forEach(addNewsEditor);
    refreshNewsIndexes();
  }

  function collectNewsPayload() {
    return Array.prototype.slice.call($("news-list").querySelectorAll(".news-item")).map(function (card) {
      var find = function (field) {
        var control = card.querySelector('[data-news-field="' + field + '"]');
        return control ? control.value.trim() : "";
      };
      var payload = {
        source_name: find("source_name"),
        url: find("url"),
        published_at: fromLocalDatetime(find("published_at")),
        summary: find("summary")
      };
      if (card.dataset.newsId) payload.news_id = card.dataset.newsId;
      return payload;
    });
  }

  function formCoordinates() {
    var latitude = Number(form.elements.latitude.value);
    var longitude = Number(form.elements.longitude.value);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude) || latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) {
      throw new Error("请输入有效的经纬度。");
    }
    return { latitude: latitude, longitude: longitude };
  }

  function formPayload() {
    var coords = formCoordinates();
    return {
      title: form.elements.title.value.trim(),
      description: form.elements.description.value.trim(),
      latitude: coords.latitude,
      longitude: coords.longitude,
      status: form.elements.status.value,
      visibility: form.elements.visibility.value,
      event_time: fromLocalDatetime(form.elements.event_time.value),
      location_text: form.elements.location_text.value.trim() || null,
      point_type: form.elements.point_type.value,
      news: collectNewsPayload()
    };
  }

  function savePoint() {
    var payload;
    try {
      payload = formPayload();
    } catch (error) {
      showMessage(error.message, false);
      return Promise.resolve();
    }
    if (!payload.title || !payload.description || !payload.news.length || payload.news.some(function (news) { return !news.source_name || !news.url || !news.summary; })) {
      showMessage("请完整填写点位和新闻字段。", false);
      return Promise.resolve();
    }

    var method = state.selectedPointId ? "PATCH" : "POST";
    var path = state.selectedPointId ? "/v1/duck/admin/points/" + encodeURIComponent(state.selectedPointId) : "/v1/duck/admin/points";
    return api(path, {
      method: method,
      headers: authHeaders(),
      body: JSON.stringify(payload)
    }).then(function (point) {
      state.selectedPointId = point.point_id;
      if (state.sourceRawId) {
        return markSubmission(state.sourceRawId, "converted", point.point_id, "已转成点位草稿").then(function () { return point; });
      }
      return point;
    }).then(function (point) {
      return refreshAll().then(function () {
        selectPoint(point.point_id);
        var message = "点位已保存为草稿。";
        if (point.visibility === "published") message = "点位已发布，前台刷新后可见。";
        if (point.visibility === "hidden") message = "点位已隐藏，前台不会显示。";
        showMessage(message, true);
      });
    }).catch(function (error) {
      showMessage(error.message || "保存失败", false);
    });
  }

  function publicDescription(submission) {
    return String(submission.body || "")
      .split(/\r?\n/)
      .filter(function (line) { return !/^联系方式[:：]/.test(line.trim()); })
      .join("\n")
      .trim() || String(submission.title || "公众投稿线索");
  }

  function parseCoordinates(text) {
    var match = String(text || "").match(/(-?\d+(?:\.\d+)?)\s*[,，\s]\s*(-?\d+(?:\.\d+)?)/);
    if (!match) return null;
    var a = Number(match[1]);
    var b = Number(match[2]);
    if (a >= -90 && a <= 90 && b >= -180 && b <= 180) return { latitude: a, longitude: b };
    if (b >= -90 && b <= 90 && a >= -180 && a <= 180) return { latitude: b, longitude: a };
    return null;
  }

  function loadSelectedSubmissionToForm() {
    var submission = state.submissions.find(function (item) { return item.raw_id === state.selectedSubmissionId; });
    if (!submission) return;
    var coords = parseCoordinates((submission.raw_metadata.location_text || "") + " " + (submission.body || "")) || DEFAULT_CENTER;
    var title = submission.title || "公众上报线索：" + (submission.raw_metadata.location_text || "待补充位置");
    state.selectedPointId = null;
    state.sourceRawId = submission.raw_id;
    setFormValues({
      title: title,
      description: publicDescription(submission),
      latitude: String(coords.latitude),
      longitude: String(coords.longitude),
      status: "unverified",
      visibility: "draft",
      event_time: toLocalDatetime(submission.published_at || submission.crawled_at),
      location_text: submission.raw_metadata.location_text || "",
      point_type: "public_report"
    });
    setNewsValues([{
      source_name: "公众线索提交",
      url: submission.url || "",
      published_at: toLocalDatetime(submission.published_at || submission.crawled_at),
      summary: publicDescription(submission).slice(0, 3000)
    }]);
    $("form-title").textContent = "从投稿创建点位";
    $("form-source-note").textContent = "来源：" + submission.raw_id + "，请拖动地图校准坐标后保存";
    renderPoints();
    drawMap();
    showMessage("投稿已载入表单，请校准坐标后保存。", true);
  }

  function markSubmission(rawId, status, relatedPointId, note) {
    return api("/v1/duck/admin/submissions/" + encodeURIComponent(rawId), {
      method: "PATCH",
      headers: authHeaders(),
      body: JSON.stringify({
        review_status: status,
        related_point_id: relatedPointId || null,
        review_note: note || null
      })
    });
  }

  function updateSelectedSubmission(status) {
    if (!state.selectedSubmissionId) return;
    return markSubmission(state.selectedSubmissionId, status, null, status === "rejected" ? "后台驳回" : "后台标记已处理")
      .then(refreshAll)
      .then(function () { showMessage("投稿状态已更新。", true); })
      .catch(function (error) { showMessage(error.message || "投稿状态更新失败", false); });
  }

  function initMap() {
    if (state.map || !window.L) return;
    state.map = L.map("admin-map", { center: [DEFAULT_CENTER.latitude, DEFAULT_CENTER.longitude], zoom: 10 });
    L.tileLayer("https://webrd01.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}", {
      attribution: "© 高德地图",
      maxZoom: 18
    }).addTo(state.map);
    state.layer = L.layerGroup().addTo(state.map);
    window.setTimeout(function () { state.map.invalidateSize(); }, 50);
  }

  function drawMap() {
    if (!state.map || !state.layer || !window.L) return;
    state.layer.clearLayers();
    var bounds = [];
    state.points.forEach(function (point) {
      var coords = [Number(point.latitude), Number(point.longitude)];
      if (!Number.isFinite(coords[0]) || !Number.isFinite(coords[1])) return;
      bounds.push(coords);
      if (point.point_id === state.selectedPointId) return;
      L.circleMarker(coords, {
        radius: 7,
        color: "#5C3D1E",
        weight: 2,
        fillColor: point.visibility === "published" ? "#F08030" : "#B89A72",
        fillOpacity: 0.85
      }).addTo(state.layer).bindTooltip(point.title).on("click", function () { selectPoint(point.point_id); });
    });
    try {
      var formCoords = formCoordinates();
      var selectedCoords = [formCoords.latitude, formCoords.longitude];
      bounds.push(selectedCoords);
      var marker = L.marker(selectedCoords, { draggable: true, title: "当前编辑点位" }).addTo(state.layer);
      marker.bindTooltip("拖拽调整当前点位坐标", { direction: "top" });
      marker.on("dragend", function () {
        var next = marker.getLatLng();
        form.elements.latitude.value = String(Math.round(next.lat * 1000000) / 1000000);
        form.elements.longitude.value = String(Math.round(next.lng * 1000000) / 1000000);
        showMessage("坐标已更新，保存后才会同步到前台。", true);
      });
    } catch (error) {}
    if (bounds.length > 1) {
      state.map.fitBounds(bounds, { padding: [32, 32], maxZoom: 12 });
    } else if (bounds.length === 1) {
      state.map.setView(bounds[0], 11);
    }
  }

  $("login-form").addEventListener("submit", function (event) {
    event.preventDefault();
    $("login-error").className = "msg err";
    verifyLogin($("token-input").value).catch(function (error) {
      $("login-error").className = "msg show err";
      $("login-error").textContent = error.message || "口令验证失败";
    });
  });
  $("refresh-btn").addEventListener("click", refreshAll);
  $("logout-btn").addEventListener("click", function () {
    sessionStorage.removeItem(TOKEN_KEY);
    state.token = "";
    $("login-panel").hidden = false;
    $("admin-page").hidden = true;
    $("top-actions").hidden = true;
  });
  $("new-point-btn").addEventListener("click", newPoint);
  $("add-news-btn").addEventListener("click", function () { addNewsEditor(emptyNewsItem()); });
  $("point-filter").addEventListener("change", renderPoints);
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    savePoint();
  });
  $("load-submission-btn").addEventListener("click", loadSelectedSubmissionToForm);
  $("process-submission-btn").addEventListener("click", function () { updateSelectedSubmission("processed"); });
  $("reject-submission-btn").addEventListener("click", function () { updateSelectedSubmission("rejected"); });
  ["latitude", "longitude"].forEach(function (name) {
    form.elements[name].addEventListener("change", drawMap);
  });

  setFormValues(emptyForm());
  setNewsValues([emptyNewsItem()]);
  if (state.token) {
    verifyLogin(state.token).catch(function () {
      sessionStorage.removeItem(TOKEN_KEY);
      state.token = "";
    });
  }
})();
