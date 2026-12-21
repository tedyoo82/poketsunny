// 포케써니 홍보 페이지 스크립트

(function () {
  "use strict";

  // --- 방문자 카운팅 (Firebase Realtime Database) ---
  function trackVisit() {
    var badge = document.querySelector(".visit-badge");
    if (!badge) return;

    initFirebase();
    var visitDb = fbDb;

    // 카운트 증가 후 바로 읽기 (transaction 완료 후)
    visitDb.ref("visits/count").transaction(function (current) {
      return (current || 0) + 1;
    }, function (err, committed, snap) {
      if (committed && snap) {
        var count = snap.val() || 0;
        badge.textContent = count.toLocaleString("ko-KR");
      } else {
        console.warn("[pokesunny] visit counter transaction failed:", err);
        badge.textContent = "—";
      }
    }, true); // applyLocally=true: 즉시 UI 업데이트 + 백그라운드 동기화
  }

  // --- inline data 읽기 (GitHub Actions이 HTML에 임베드) ---
  function getInlineData(id, fallback) {
    var el = document.getElementById(id);
    if (!el) return fallback;
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      console.warn("[pokesunny] failed to parse #" + id + ":", e);
      return fallback;
    }
  }

  // --- 숫자 카운트업 (히어로 통계) ---
  function animateCount(el) {
    var target = parseInt(el.getAttribute("data-count"), 10);
    if (isNaN(target)) return;

    var valEl = el.querySelector(".stat__val");
    if (!valEl) return;

    var duration = 1400;
    var start = null;

    function fmt(n) {
      return n.toLocaleString("ko-KR");
    }

    function step(ts) {
      if (start === null) start = ts;
      var progress = Math.min((ts - start) / duration, 1);
      // ease-out
      var eased = 1 - Math.pow(1 - progress, 3);
      valEl.textContent = fmt(Math.floor(eased * target));
      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        valEl.textContent = fmt(target);
      }
    }
    requestAnimationFrame(step);
  }

  // --- 스크롤 리빌 + 숫자 트리거 (IntersectionObserver) ---
  function init() {
    // 카드/소개/CTA를 스크롤 리빌 대상 클래스로 표시
    addRevealClass();

    var counters = document.querySelectorAll(".stat__num");

    // stats inline data 읽기
    var stats = getInlineData("inline-data", null);
    var mapping = null;
    if (stats) {
      mapping = {
        subscribers: counters[0],
        videos: counters[1],
        views: counters[2],
      };
      Object.keys(mapping).forEach(function (key) {
        var el = mapping[key];
        var val = stats[key];
        if (el && typeof val === "number" && val > 0) {
          el.setAttribute("data-count", val);
        }
      });
    }

    var revealed = false;

    function setChangeIndicator(el, key) {
      if (!stats) return;
      var changeVal = stats["change_" + key];
      if (typeof changeVal !== "number") return;
      var changeEl = el.querySelector(".stat__change");
      if (!changeEl) return;
      if (changeVal > 0) {
        changeEl.textContent = "↑ +" + changeVal.toLocaleString("ko-KR");
        changeEl.className = "stat__change stat__change--up";
      } else if (changeVal < 0) {
        changeEl.textContent = "↓ " + changeVal.toLocaleString("ko-KR");
        changeEl.className = "stat__change stat__change--down";
      } else {
        changeEl.textContent = "—";
        changeEl.className = "stat__change stat__change--none";
      }
    }

    function startCounters() {
      if (revealed) return;
      revealed = true;
      counters.forEach(function (el, idx) {
        var target = parseInt(el.getAttribute("data-count"), 10);
        if (isNaN(target)) return;
        var valEl = el.querySelector(".stat__val");
        var current = valEl ? parseInt(valEl.textContent.replace(/[^0-9]/g, ""), 10) : 0;
        if (current !== target) {
          animateCount(el);
        }
        // 증감 표시 설정 (애니메이션 여부와 관계없이 항상 실행)
        if (mapping) {
          var keys = Object.keys(mapping);
          if (idx < keys.length) {
            setChangeIndicator(el, keys[idx]);
          }
        }
      });
    }

    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          if (entry.target.classList.contains("reveal")) {
            entry.target.classList.add("is-visible");
          }
          io.unobserve(entry.target);
        });
      }, { threshold: 0.15 });

      document.querySelectorAll(".reveal").forEach(function (el) {
        io.observe(el);
      });

      var cio = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            startCounters();
            cio.disconnect();
          }
        });
      }, { threshold: 0.4 });
      if (counters.length) cio.observe(counters[0]);
    } else {
      // 폴백: 즉시 표시
      document.querySelectorAll(".reveal").forEach(function (el) {
        el.classList.add("is-visible");
      });
      startCounters();
    }

    // 방문자 카운팅
    trackVisit();

    // 최근 영상 로드
    loadVideos();

    // Pokémon GO 뉴스 로드
    loadNews();

    // Pokémon GO 이벤트 로드
    loadEvents();
  }

  function addRevealClass() {
    [".about", ".card", ".cta", ".vid-card"].forEach(function (sel) {
      document.querySelectorAll(sel).forEach(function (el) {
        el.classList.add("reveal");
      });
    });
  }

  // --- 최근 영상 렌더링 ---
  function loadVideos() {
    var grid = document.getElementById("vid-grid");
    if (!grid) return;

    var FALLBACK = [
      { id: "35MOoSt5-wI", title: "잠들기 전 듣는 포켓몬 이야기｜신화 속 펄기아와 세계의 탄생", views: "113", published: "2주 전", duration: "11:16", thumb: "https://i.ytimg.com/vi/35MOoSt5-wI/hqdefault.jpg" },
      { id: "isO37PGtYtY", title: "잠들기 전 듣는 포켓몬 이야기｜시간의 신 디아루가", views: "177", published: "3주 전", duration: "3:09", thumb: "https://i.ytimg.com/vi/isO37PGtYtY/hqdefault.jpg" },
      { id: "VkNF1t4fHZw", title: "이벨타르의 모든 것 | 제르네아스·지가르데와 6세대 XYZ 이야기", views: "511", published: "1개월 전", duration: "3:19", thumb: "https://i.ytimg.com/vi/VkNF1t4fHZw/hqdefault.jpg" },
      { id: "byM2LSyQXpc", title: "바다를 지배하는 가이오가🌊 그란돈·레쿠쟈 관계부터 약점·졸업스킬까지", views: "276", published: "1개월 전", duration: "2:39", thumb: "https://i.ytimg.com/vi/byM2LSyQXpc/hqdefault.jpg" },
      { id: "vZ9tZgDEB-M", title: "지가르데, 어디까지 알고 있니?! 3가지 폼부터 셀 250개까지!!", views: "758", published: "1개월 전", duration: "3:32", thumb: "https://i.ytimg.com/vi/vZ9tZgDEB-M/hqdefault.jpg" },
      { id: "qSThcQmNdeA", title: "황혼의 갈기 네크로즈마, 왜 합체했을까? 특징부터 졸업스킬까지!", views: "198", published: "1개월 전", duration: "3:24", thumb: "https://i.ytimg.com/vi/qSThcQmNdeA/hqdefault.jpg" }
    ];

    function render(videos) {
      grid.innerHTML = "";
      videos.forEach(function (v) {
        var a = document.createElement("a");
        a.className = "vid-card";
        a.href = "https://www.youtube.com/watch?v=" + v.id;
        a.target = "_blank";
        a.rel = "noopener";

        var viewsNum = v.views ? parseInt(v.views.replace(/,/g, ""), 10) : 0;
        var viewsText = viewsNum ? viewsNum.toLocaleString("ko-KR") + "회" : "";

        a.innerHTML =
          '<div class="vid-card__thumb">' +
            '<img src="' + v.thumb + '" alt="' + v.title.replace(/"/g, '&quot;') + '" loading="lazy" />' +
            (v.duration ? '<span class="vid-card__dur">' + v.duration + '</span>' : '') +
          '</div>' +
          '<div class="vid-card__body">' +
            '<h3 class="vid-card__title">' + v.title + '</h3>' +
            '<div class="vid-card__meta">' +
              (viewsText ? '<span>' + viewsText + '</span>' : '') +
              (v.published ? '<span>' + v.published + '</span>' : '') +
            '</div>' +
          '</div>';

        grid.appendChild(a);
      });

      // 렌더링 후 reveal class 적용
      addRevealClass();
      if ("IntersectionObserver" in window) {
        var io2 = new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              io2.unobserve(entry.target);
            }
          });
        }, { threshold: 0.15 });
        grid.querySelectorAll(".vid-card").forEach(function (el) {
          io2.observe(el);
        });
      } else {
        grid.querySelectorAll(".vid-card").forEach(function (el) {
          el.classList.add("is-visible");
        });
      }
    }

    var videos = getInlineData("inline-videos", null);
    if (Array.isArray(videos) && videos.length > 0) {
      render(videos);
    } else {
      console.warn("[pokesunny] inline-videos not found, using fallback");
      render(FALLBACK);
    }
  }

  // --- Pokémon GO 이벤트 렌더링 ---
  var EVENT_TYPE_LABELS = {
    community: "커뮤니티",
    raid: "레이드",
    supermega: "슈퍼메가",
    hatch: "부화",
    maxbattle: "맥스배틀",
    wildweek: "와일드 위크",
    research: "리서치",
    store: "스토어",
    season: "시즌",
    collab: "컬라보",
    special: "특별",
    wildarea: "와일드 에리어",
    unknown: "기타",
  };

  function loadEvents() {
    var nowEl = document.getElementById("event-now-card");
    var listEl = document.getElementById("event-list");
    if (!nowEl || !listEl) return;

    var FALLBACK = [
      {
        url: "https://pokemongo.com/ko/news/",
        name: "Pokémon GO 공식 이벤트 확인하기",
        type: "special",
        dates: [],
        summary: "공식 이벤트 페이지에서 최신 정보를 확인하세요.",
        image: "",
      },
    ];

    // 이벤트 타입 → 이모지 매핑
    var TYPE_EMOJI = {
      community: "🟢",
      raid: "🔴",
      supermega: "🟡",
      hatch: "🐣",
      maxbattle: "🟣",
      wildweek: "🟠",
      research: "🔵",
      store: "🟡",
      season: "💜",
      collab: "🩵",
      special: "❄️",
      unknown: "⚪",
    };

    function formatDate(dateStr) {
      if (!dateStr) return "";
      var parts = dateStr.split("-");
      if (parts.length === 3) {
        return parts[1] + "/" + parts[2];
      }
      return dateStr;
    }

    function deriveEventName(url) {
      try {
        var path = new URL(url).pathname;
        var parts = path.split("/").filter(Boolean);
        var slug = parts.pop() || "";

        // URL 슬러그 → 한국어 이벤트명 매핑
        var NAME_MAP = {
          "community-day-december-2026": "12월 커뮤니티 데이",
          "duolingo-2026": "듀올링고 2026",
          "pokemon-crocs-2026": "포켓몬 크록스 2026",
          "save-the-date-s25": "25시즌 저장하기",
          "black-friday-2026": "블랙프라이데이 2026",
          "gowildarea-2026-timed-research": "고와일드에리어 2026 타임드 리서치",
          "clefable-super-mega-raid-day-2026": "클레페이블 슈퍼 메가 레이드 데이 2026",
          "community-meetups-go-wild-area-2026-details-asia-pacific": "고와일드에리어 2026 커뮤니티 미트업",
          "forever-stamp-rally-go-wild-area-2026": "고와일드에리어 2026 포에버 스탬프 라리",
          "get-ready-for-gowildarea-2026": "고와일드에리어 2026 준비하기",
        };

        if (NAME_MAP[slug]) return NAME_MAP[slug];

        return slug
          .replace(/[-_]+/g, " ")
          .replace(/\b\w/g, function (c) {
            return c.toUpperCase();
          });
      } catch (e) {
        return "";
      }
    }

    function render(events) {
      if (!events || events.length === 0) {
        nowEl.innerHTML = '<div class="event-now__loading">현재 진행 중인 이벤트가 없어요</div>';
        listEl.innerHTML = "";
        return;
      }

      var now = new Date();
      now.setHours(0, 0, 0, 0);

      var activeEvents = [];
      var upcomingEvents = [];

      events.forEach(function (ev) {
        var isFuture = true;
        if (ev.dates && ev.dates.length > 0) {
          var endDate = ev.dates[ev.dates.length - 1];
          var endParts = endDate.split("-");
          if (endParts.length === 3) {
            var end = new Date(endParts[0], endParts[1] - 1, endParts[2]);
            if (end < now) isFuture = false;
          }
        }
        if (isFuture) activeEvents.push(ev);
      });

      // NOW EVENT: 최신 현재 이벤트 1개
      if (activeEvents.length > 0) {
        var current = activeEvents[0];
        var datesText = "";
        if (current.dates && current.dates.length > 0) {
          if (current.dates.length === 1) {
            datesText = formatDate(current.dates[0]);
          } else {
            datesText = formatDate(current.dates[0]) + " ~ " + formatDate(current.dates[current.dates.length - 1]);
          }
        }

        var displayName = current.name;
        if (displayName.indexOf("와일드 에리어알림") !== -1) {
          displayName = deriveEventName(current.url) || displayName;
        }

        var currentLink = current.localUrl || current.url;
        var currentTarget = current.localUrl ? "" : ' target="_blank" rel="noopener"';
        nowEl.innerHTML =
          '<a href="' + escapeHtml(currentLink) + '"' + currentTarget + ' class="event-now__card-link">' +
          '<div class="event-now__name">' + escapeHtml(displayName) + '</div>' +
          '<div class="event-now__dates">현재 진행 중! ' + datesText + "</div></a>";
      } else {
        nowEl.innerHTML = '<div class="event-now__loading">현재 진행 중인 이벤트가 없어요</div>';
      }

      // UPCOMING: 현재 이벤트를 제외한 미래 이벤트들
      var upcoming = activeEvents.length > 1 ? activeEvents.slice(1) : events.filter(function (ev) {
        if (!ev.dates || ev.dates.length === 0) return false;
        var endDate = ev.dates[ev.dates.length - 1];
        var endParts = endDate.split("-");
        if (endParts.length !== 3) return false;
        var end = new Date(endParts[0], endParts[1] - 1, endParts[2]);
        return end >= now;
      });

      // 과거 이벤트도 일정 기간 지난 것만 upcoming에 추가 (다음 이벤트로 표시)
      if (upcoming.length === 0) {
        events.forEach(function (ev) {
          if (!ev.dates || ev.dates.length === 0) return;
          var endDate = ev.dates[ev.dates.length - 1];
          var endParts = endDate.split("-");
          if (endParts.length !== 3) return;
          var end = new Date(endParts[0], endParts[1] - 1, endParts[2]);
          var daysSince = (now - end) / (1000 * 60 * 60 * 24);
          if (daysSince <= 30) {
            upcoming.push(ev);
          }
        });
      }

      // 이벤트 타입별 이모지 매핑
      var typeEmoji = {
        community: "🟢",
        raid: "🔴",
        supermega: "🟡",
        hatch: "🐣",
        maxbattle: "🟣",
        wildweek: "🟠",
        research: "🔵",
        store: "🟡",
        season: "💜",
        collab: "🩵",
        special: "❄️",
        unknown: "⚪",
      };

      listEl.innerHTML = "";

      if (upcoming.length === 0) {
        listEl.innerHTML = '<div class="event-now__loading">다음 이벤트가 아직 등록되지 않았어요</div>';
        return;
      }

      upcoming.forEach(function (ev) {
        var a = document.createElement("a");
        a.className = "event-row";
        a.href = ev.localUrl || ev.url;
        if (!ev.localUrl) {
          a.target = "_blank";
          a.rel = "noopener";
        }

        var emoji = typeEmoji[ev.type] || "⚪";
        var datesText = "";
        if (ev.dates && ev.dates.length > 0) {
          if (ev.dates.length === 1) {
            datesText = formatDate(ev.dates[0]);
          } else {
            datesText = formatDate(ev.dates[0]) + "~" + formatDate(ev.dates[ev.dates.length - 1]);
          }
        }

        var displayName = ev.name;
        if (displayName.indexOf("와일드 에리어알림") !== -1) {
          displayName = deriveEventName(ev.url) || displayName;
        }

        a.innerHTML =
          '<span class="event-row__date">' + datesText + "</span>" +
          '<span class="event-row__emoji">' + emoji + "</span>" +
          '<span class="event-row__name">' + escapeHtml(displayName) + "</span>";

        listEl.appendChild(a);
      });
    }

    var events = getInlineData("inline-events", null);
    if (Array.isArray(events) && events.length > 0) {
      render(events);
    } else {
      console.warn("[pokesunny] inline-events not found, using fallback");
      render(FALLBACK);
    }
  }

  // --- Pokémon GO 뉴스 렌더링 ---
  function loadNews() {
    var grid = document.getElementById("news-grid");
    if (!grid) return;

    var FALLBACK = [
      { url: "https://pokemongo.com/ko/news/", title: "Pokémon GO 뉴스", summary: "Pokémon GO 공식 한국어 뉴스입니다.", image: "", published: "2026-11-14" },
    ];

    function render(news) {
      grid.innerHTML = "";
      news.forEach(function (n) {
        var a = document.createElement("a");
        a.className = "news-card";
        a.href = "news-detail.html?url=" + encodeURIComponent(n.url);
        a.target = "";
        a.rel = "noopener";

        var pubDate = n.published ? new Date(n.published).toLocaleDateString("ko-KR") : "";

        a.innerHTML =
          (n.image ? '<div class="news-card__thumb">' +
            '<img src="' + n.image + '" alt="" loading="lazy" />' +
          '</div>' : '') +
          '<div class="news-card__body">' +
            '<h3 class="news-card__title">' + escapeHtml(n.title) + '</h3>' +
            (n.summary ? '<p class="news-card__summary">' + escapeHtml(n.summary) + '</p>' : '') +
            '<div class="news-card__meta">' +
              (pubDate ? '<span>' + pubDate + '</span>' : '') +
            '</div>' +
          '</div>';

        grid.appendChild(a);
      });

      // 렌더링 후 reveal class 적용
      addRevealClass();
      if ("IntersectionObserver" in window) {
        var io2 = new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              io2.unobserve(entry.target);
            }
          });
        }, { threshold: 0.15 });
        grid.querySelectorAll(".news-card").forEach(function (el) {
          io2.observe(el);
        });
      } else {
        grid.querySelectorAll(".news-card").forEach(function (el) {
          el.classList.add("is-visible");
        });
      }
    }

    var news = getInlineData("inline-news", null);
    if (Array.isArray(news) && news.length > 0) {
      render(news);
    } else {
      console.warn("[pokesunny] inline-news not found, using fallback");
      render(FALLBACK);
    }
  }

  // ---게시판(Firebase Realtime Database 기반) ---
  var FB_CONFIG = {
    apiKey: "AIzaSyAqptwwzfKOiuGFqM3gQEr9E7tTGF_CmGc",
    authDomain: "pokesunny-guestbook.firebaseapp.com",
    databaseURL: "https://pokesunny-guestbook-default-rtdb.firebaseio.com",
    projectId: "pokesunny-guestbook",
    storageBucket: "pokesunny-guestbook.firebasestorage.app",
    messagingSenderId: "",
    appId: ""
  };

  var ADMIN_PIN = "pokesunny2026"; // 관리자 PIN
  var fbApp = null;
  var fbDb = null;
  var isAdmin = false;
  var editingId = null; // 수정 중인 메시지 ID

  function initFirebase() {
    if (fbDb) return;
    fbApp = firebase.initializeApp(FB_CONFIG);
    fbDb = firebase.database();
  }

  function escapeHtml(str) {
    var div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function timeAgo(ts) {
    var date = new Date(ts);
    var now = new Date();
    var diff = Math.floor((now - date) / 1000);
    if (diff < 60) return "방금 전";
    if (diff < 3600) return Math.floor(diff / 60) + "분 전";
    if (diff < 86400) return Math.floor(diff / 3600) + "시간 전";
    if (diff < 2592000) return Math.floor(diff / 86400) + "일 전";
    if (diff < 31536000) return Math.floor(diff / 2592000) + "개월 전";
    return Math.floor(diff / 31536000) + "년 전";
  }

  // --- 관리자 토글 ---
  function toggleAdmin() {
    if (isAdmin) {
      isAdmin = false;
      localStorage.removeItem("pokesunny_admin");
      document.body.classList.remove("admin-mode");
      document.getElementById("admin-badge").style.display = "none";
      loadMessages();
      return;
    }
    var pin = prompt("관리자 PIN을 입력해주세요:");
    if (pin === null) return;
    if (pin === ADMIN_PIN) {
      isAdmin = true;
      localStorage.setItem("pokesunny_admin", "1");
      document.body.classList.add("admin-mode");
      document.getElementById("admin-badge").style.display = "inline-block";
      loadMessages();
    } else {
      alert("PIN이 올바르지 않아요.");
    }
  }

  // --- 메시지 삭제 ---
  function deleteMessage(id) {
    if (!confirm("이 메시지를 삭제할까요?")) return;
    fbDb.ref("messages/" + id).remove()
      .then(function () {
        loadMessages();
      })
      .catch(function (err) {
        console.warn("[pokesunny] delete failed:", err);
        alert("삭제에 실패했어요. 다시 시도해주세요.");
      });
  }

  // --- 메시지 수정 (관리자) ---
  function startEdit(id, name, msg) {
    var nameInput = document.getElementById("board-name");
    var msgInput = document.getElementById("board-msg");
    var btn = document.getElementById("board-submit");
    var cancelBtn = document.getElementById("board-cancel");

    editingId = id;
    nameInput.value = name;
    msgInput.value = msg;
    btn.innerHTML = '✏️ 수정 저장';
    cancelBtn.style.display = "inline-block";

    // 폼으로 스크롤
    document.getElementById("board-form").scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function cancelEdit() {
    editingId = null;
    var form = document.getElementById("board-form");
    form.reset();
    var btn = document.getElementById("board-submit");
    var cancelBtn = document.getElementById("board-cancel");
    btn.innerHTML =
      '<svg viewBox="0 0 24 24" class="ic" aria-hidden="true"><path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7Z"/></svg>' +
      ' 메시지 남기기';
    cancelBtn.style.display = "none";
  }

  // --- 메시지 로드 + 렌더링 ---
  function loadMessages() {
    var list = document.getElementById("board-list");
    if (!list) return;

    initFirebase();
    fbDb.ref("messages").once("value", function (snap) {
      var data = snap.val();
      if (!data) {
        list.innerHTML = '<div class="board__empty">아직 메시지가 없어요.<br />첫 번째 메시지를 남겨보세요! ✨</div>';
        return;
      }
      var msgs = Object.keys(data).map(function (key) {
        var m = data[key];
        m._id = key;
        return m;
      }).sort(function (a, b) { return b.ts - a.ts; });

      if (msgs.length === 0) {
        list.innerHTML = '<div class="board__empty">아직 메시지가 없어요.<br />첫 번째 메시지를 남겨보세요! ✨</div>';
        return;
      }

      list.innerHTML = "";
      msgs.forEach(function (m) {
        var name = m.name || "방문자";
        var msg = m.msg || "";
        var time = timeAgo(m.ts);

        var el = document.createElement("div");
        el.className = "board__item" + (isAdmin ? " board__item--admin" : "");

        var actionsHtml = "";
        if (isAdmin) {
          actionsHtml =
            '<div class="board__item-actions">' +
              '<button class="board__btn-edit" data-id="' + m._id + '" title="수정">' +
                '<svg viewBox="0 0 24 24" width="14" height="14"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
              '</button>' +
              '<button class="board__btn-del" data-id="' + m._id + '" title="삭제">' +
                '<svg viewBox="0 0 24 24" width="14" height="14"><path d="M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2m3 0v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
              '</button>' +
            '</div>';
        }

        el.innerHTML =
          '<div class="board__item-head">' +
            '<span class="board__item-name">' + escapeHtml(name) + '</span>' +
            '<span class="board__item-time">' + escapeHtml(time) + '</span>' +
            actionsHtml +
          '</div>' +
          '<p class="board__item-msg">' + escapeHtml(msg) + '</p>';
        list.appendChild(el);
      });

      // 수정/삭제 버튼 이벤트 바인딩
      if (isAdmin) {
        list.querySelectorAll(".board__btn-del").forEach(function (btn) {
          btn.addEventListener("click", function () {
            deleteMessage(btn.getAttribute("data-id"));
          });
        });
        list.querySelectorAll(".board__btn-edit").forEach(function (btn) {
          btn.addEventListener("click", function () {
            var id = btn.getAttribute("data-id");
            var msgData = data[id];
            startEdit(id, msgData.name || "방문자", msgData.msg || "");
          });
        });
      }
    }, function (err) {
      console.warn("[pokesunny] messages fetch failed:", err);
      list.innerHTML = '<div class="board__error">메시지를 불러오지 못했어요. 잠시 후 다시 시도해주세요.</div>';
    });
  }

  function initBoard() {
    var form = document.getElementById("board-form");
    var list = document.getElementById("board-list");
    if (!form || !list) return;

    // 저장된 관리자 세션 복원
    if (localStorage.getItem("pokesunny_admin") === "1") {
      isAdmin = true;
      document.body.classList.add("admin-mode");
      document.getElementById("admin-badge").style.display = "inline-block";
    }

    // 메시지 로드
    loadMessages();

    // 실시간 업데이트 구독 (child_added + child_changed + child_removed)
    initFirebase();
    fbDb.ref("messages").on("value", function () {
      loadMessages();
    });

    // 관리자 토글 버튼
    var adminBtn = document.getElementById("board-admin-btn");
    if (adminBtn) {
      adminBtn.addEventListener("click", toggleAdmin);
    }

    // 제출 핸들러 (새 메시지 + 수정 저장)
    form.addEventListener("submit", function (e) {
      e.preventDefault();

      var nameInput = document.getElementById("board-name");
      var msgInput = document.getElementById("board-msg");
      var btn = document.getElementById("board-submit");

      var name = nameInput.value.trim() || "방문자";
      var msg = msgInput.value.trim();

      if (!msg) return;

      btn.disabled = true;
      btn.innerHTML = editingId ? '저장 중…' : '남기는 중…';

      var promise;
      if (editingId) {
        // 수정 모드
        promise = fbDb.ref("messages/" + editingId).set({
          name: name,
          msg: msg,
          ts: Date.now()
        });
      } else {
        // 새 메시지
        promise = fbDb.ref("messages").push({
          name: name,
          msg: msg,
          ts: Date.now()
        });
      }

      var wasEdit = editingId;

      promise
        .then(function () {
          form.reset();
          cancelEdit();
          btn.disabled = false;
          btn.innerHTML =
            '<svg viewBox="0 0 24 24" class="ic" aria-hidden="true"><path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7Z"/></svg>' +
            ' 메시지 남기기';

          var notify = document.createElement("div");
          notify.className = "board__notify";
          notify.textContent = wasEdit ? "✅ 메시지가 수정되었어요!" : "✨ 메시지가 남겨졌어요!";
          list.parentNode.insertBefore(notify, list);
          setTimeout(function () {
            if (notify.parentNode) notify.remove();
          }, 4000);
        })
        .catch(function (err) {
          console.warn("[pokesunny] submit failed:", err);
          btn.disabled = false;
          btn.innerHTML = editingId ? '✏️ 수정 저장' :
            '<svg viewBox="0 0 24 24" class="ic" aria-hidden="true"><path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7Z"/></svg>' +
            ' 메시지 남기기';
          alert("저장에 실패했어요. 네트워크 오류일 수 있습니다.");
        });
    });

    // 수정 취소 버튼
    var cancelBtn = document.getElementById("board-cancel");
    if (cancelBtn) {
      cancelBtn.addEventListener("click", cancelEdit);
    }
  }

  // init에 개시판 추가
  var _origInit = init;
  function _extendedInit() {
    _origInit();
    initBoard();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", _extendedInit);
  } else {
    _extendedInit();
  }
})();
