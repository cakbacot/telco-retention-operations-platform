const { createApp, reactive, ref, computed, onMounted } = Vue;

const TOKEN_KEY = "retainops_access_token";

const defaultCustomer = () => ({
  gender: "Female",
  SeniorCitizen: "No",
  Partner: "No",
  Dependents: "No",
  tenure: 12,
  PhoneService: "Yes",
  MultipleLines: "No",
  InternetService: "Fiber optic",
  OnlineSecurity: "No",
  OnlineBackup: "No",
  DeviceProtection: "No",
  TechSupport: "No",
  StreamingTV: "No",
  StreamingMovies: "No",
  Contract: "Month-to-month",
  PaperlessBilling: "Yes",
  PaymentMethod: "Electronic check",
  MonthlyCharges: 74.5,
});

const presets = {
  risky: {
    ...defaultCustomer(),
    tenure: 2,
    MonthlyCharges: 89.5,
    InternetService: "Fiber optic",
    Contract: "Month-to-month",
    PaymentMethod: "Electronic check",
  },
  loyal: {
    ...defaultCustomer(),
    tenure: 60,
    MonthlyCharges: 48.2,
    InternetService: "DSL",
    Contract: "Two year",
    PaymentMethod: "Bank transfer (automatic)",
    Partner: "Yes",
    Dependents: "Yes",
    OnlineSecurity: "Yes",
    TechSupport: "Yes",
    PaperlessBilling: "No",
  },
};

createApp({
  setup() {
    const token = ref(localStorage.getItem(TOKEN_KEY) || "");
    const user = ref(null);
    const activeTab = ref("dashboard");
    const busy = ref(false);
    const authError = ref("");
    const flashError = ref("");
    const flashOk = ref("");

    const loginForm = reactive({ username: "", password: "" });

    const summary = ref(null);
    const modelInfo = ref(null);

    const customers = ref([]);
    const custFilter = reactive({ q: "", risk: "", contract: "" });
    const showAddCustomer = ref(false);
    const newCust = reactive({ customer_code: "CUST-1031", full_name: "", ...defaultCustomer() });

    const cases = ref([]);
    const caseFilter = reactive({ status: "", priority: "" });
    const selectedCase = ref(null);
    const assignees = ref([]);
    const caseEdit = reactive({
      status: "Open",
      priority: "High",
      assigned_to: null,
      recommended_offer: "",
      note: "",
    });

    const simForm = reactive(defaultCustomer());
    const simTotalCharges = ref(null);
    const simResult = ref(null);

    const batchCsvText = ref("");
    const batchPersist = ref(false);
    const batchResults = ref([]);

    const auditLogs = ref([]);
    const usersList = ref([]);
    const newUser = reactive({ username: "", full_name: "", role: "agent", password: "" });

    const opt = {
      Contract: ["Month-to-month", "One year", "Two year"],
      PaymentMethod: [
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
      ],
      InternetService: ["DSL", "Fiber optic", "No"],
      phone: ["Yes", "No", "No phone service"],
      net: ["Yes", "No", "No internet service"],
    };

    const addons = [
      { key: "OnlineSecurity", label: "Online Security" },
      { key: "OnlineBackup", label: "Online Backup" },
      { key: "DeviceProtection", label: "Device Protection" },
      { key: "TechSupport", label: "Tech Support" },
      { key: "StreamingTV", label: "Streaming TV" },
      { key: "StreamingMovies", label: "Streaming Movies" },
    ];

    const caseStatuses = ["Open", "Contacted", "Offer Sent", "Retained", "Churned"];

    const canManageData = computed(() => user.value && ["admin", "lead"].includes(user.value.role));

    const visibleTabs = computed(() => {
      const base = [
        { id: "dashboard", idx: "01", label: "Ringkasan" },
        { id: "customers", idx: "02", label: "Antrean Pelanggan" },
        { id: "cases", idx: "03", label: "Kasus Retensi" },
        { id: "simulator", idx: "04", label: "Simulasi Skor" },
        { id: "batch", idx: "05", label: "Batch CSV" },
      ];
      if (canManageData.value) {
        base.push({ id: "admin", idx: "06", label: "Audit & Akun" });
      }
      return base;
    });

    async function apiFetch(path, options = {}) {
      const headers = { ...(options.headers || {}) };
      if (token.value) headers["Authorization"] = `Bearer ${token.value}`;
      if (options.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
      const res = await fetch(path, { ...options, headers });
      if (res.status === 401 && user.value) {
        logout();
        throw new Error("Sesi telah berakhir. Silakan masuk kembali.");
      }
      if (!res.ok) {
        let msg = `Permintaan gagal (HTTP ${res.status})`;
        try {
          const errJson = await res.json();
          if (typeof errJson.detail === "string") msg = errJson.detail;
          else if (Array.isArray(errJson.detail)) msg = errJson.detail.map((e) => e.msg).join("; ");
        } catch (_) {}
        throw new Error(msg);
      }
      const ctype = res.headers.get("content-type") || "";
      return ctype.includes("application/json") ? res.json() : res.text();
    }

    function fillDemo(uname, pwd) {
      loginForm.username = uname;
      loginForm.password = pwd;
      authError.value = "";
    }

    async function handleLogin() {
      busy.value = true;
      authError.value = "";
      try {
        const data = await apiFetch("/api/auth/login", {
          method: "POST",
          body: JSON.stringify(loginForm),
        });
        token.value = data.access_token;
        localStorage.setItem(TOKEN_KEY, data.access_token);
        user.value = data.user;
        loginForm.password = "";
        activeTab.value = "dashboard";
        await loadInitialWorkspace();
      } catch (e) {
        authError.value = e.message;
      } finally {
        busy.value = false;
      }
    }

    function logout() {
      token.value = "";
      user.value = null;
      localStorage.removeItem(TOKEN_KEY);
      flashError.value = "";
      flashOk.value = "";
    }

    async function loadInitialWorkspace() {
      await Promise.all([loadDashboard(), loadAssignees()]);
    }

    async function loadDashboard() {
      try {
        const [sum, info] = await Promise.all([
          apiFetch("/api/dashboard/summary"),
          apiFetch("/api/model-info"),
        ]);
        summary.value = sum;
        modelInfo.value = info;
      } catch (e) {
        flashError.value = e.message;
      }
    }

    async function loadAssignees() {
      try {
        assignees.value = await apiFetch("/api/users/assignees");
      } catch (_) {}
    }

    async function loadCustomers() {
      try {
        const params = new URLSearchParams();
        if (custFilter.q.trim()) params.set("q", custFilter.q.trim());
        if (custFilter.risk) params.set("risk", custFilter.risk);
        if (custFilter.contract) params.set("contract", custFilter.contract);
        customers.value = await apiFetch(`/api/customers?${params.toString()}`);
      } catch (e) {
        flashError.value = e.message;
      }
    }

    async function loadCases() {
      try {
        const params = new URLSearchParams();
        if (caseFilter.status) params.set("status", caseFilter.status);
        if (caseFilter.priority) params.set("priority", caseFilter.priority);
        cases.value = await apiFetch(`/api/cases?${params.toString()}`);
        if (selectedCase.value) {
          const refreshed = cases.value.find((c) => c.id === selectedCase.value.id);
          if (refreshed) selectCase(refreshed);
        } else if (cases.value.length) {
          selectCase(cases.value[0]);
        }
      } catch (e) {
        flashError.value = e.message;
      }
    }

    function selectCase(cs) {
      selectedCase.value = cs;
      caseEdit.status = cs.status;
      caseEdit.priority = cs.priority;
      caseEdit.assigned_to = cs.assigned_to;
      caseEdit.recommended_offer = cs.recommended_offer;
      caseEdit.note = "";
    }

    function allowedNextStatuses(current) {
      const map = {
        Open: ["Open", "Contacted", "Churned"],
        Contacted: ["Contacted", "Offer Sent", "Retained", "Churned"],
        "Offer Sent": ["Offer Sent", "Contacted", "Retained", "Churned"],
        Retained: canManageData.value ? ["Retained", "Open"] : ["Retained"],
        Churned: canManageData.value ? ["Churned", "Open"] : ["Churned"],
      };
      return map[current] || [current];
    }

    async function quickOpenCase(cust) {
      busy.value = true;
      flashError.value = "";
      try {
        const created = await apiFetch("/api/cases", {
          method: "POST",
          body: JSON.stringify({
            customer_id: cust.id,
            note: `Kasus dibuka dari antrean risiko (${cust.risk_category || "Evaluasi"}, skor ${
              cust.churn_probability !== null ? (cust.churn_probability * 100).toFixed(1) + "%" : "-"
            }).`,
          }),
        });
        flashOk.value = `Kasus ${created.case_number} berhasil dibuka untuk ${cust.full_name}.`;
        activeTab.value = "cases";
        await loadCases();
        selectCase(created);
      } catch (e) {
        flashError.value = e.message;
      } finally {
        busy.value = false;
      }
    }

    async function jumpToCase(caseId) {
      activeTab.value = "cases";
      await loadCases();
      const found = cases.value.find((c) => c.id === caseId);
      if (found) selectCase(found);
    }

    async function submitCaseUpdate() {
      if (!selectedCase.value) return;
      busy.value = true;
      flashError.value = "";
      try {
        const payload = {
          status: caseEdit.status,
          priority: caseEdit.priority,
          recommended_offer: caseEdit.recommended_offer,
          note: caseEdit.note,
        };
        if (canManageData.value) payload.assigned_to = caseEdit.assigned_to;
        const updated = await apiFetch(`/api/cases/${selectedCase.value.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        flashOk.value = `Kasus ${updated.case_number} diperbarui ke status '${updated.status}'.`;
        await Promise.all([loadCases(), loadDashboard()]);
        selectCase(updated);
      } catch (e) {
        flashError.value = e.message;
      } finally {
        busy.value = false;
      }
    }

    async function submitNewCustomer() {
      busy.value = true;
      flashError.value = "";
      try {
        const created = await apiFetch("/api/customers", {
          method: "POST",
          body: JSON.stringify({
            ...newCust,
            customer_code: newCust.customer_code.toUpperCase(),
          }),
        });
        flashOk.value = `Pelanggan ${created.customer_code} disimpan dengan kategori risiko ${created.risk_category}.`;
        showAddCustomer.value = false;
        newCust.full_name = "";
        await Promise.all([loadCustomers(), loadDashboard()]);
      } catch (e) {
        flashError.value = e.message;
      } finally {
        busy.value = false;
      }
    }

    function applyPreset(key) {
      Object.assign(simForm, presets[key]);
      simTotalCharges.value = null;
      simResult.value = null;
    }

    async function submitSimulation() {
      busy.value = true;
      flashError.value = "";
      const payload = { ...simForm };
      if (simTotalCharges.value !== null && simTotalCharges.value !== "") {
        payload.TotalCharges = simTotalCharges.value;
      }
      try {
        simResult.value = await apiFetch("/api/predict", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      } catch (e) {
        flashError.value = e.message;
      } finally {
        busy.value = false;
      }
    }

    function onCsvFileChange(ev) {
      const f = ev.target.files && ev.target.files[0];
      if (!f) return;
      const reader = new FileReader();
      reader.onload = () => {
        batchCsvText.value = String(reader.result || "");
      };
      reader.readAsText(f);
    }

    async function downloadSampleCsv() {
      try {
        const csvText = await apiFetch("/api/batch/sample.csv");
        batchCsvText.value = csvText;
        triggerDownload("sample_batch_customers.csv", csvText);
      } catch (e) {
        flashError.value = e.message;
      }
    }

    async function downloadCustomerCsv() {
      try {
        const params = new URLSearchParams();
        if (custFilter.risk) params.set("risk", custFilter.risk);
        if (custFilter.contract) params.set("contract", custFilter.contract);
        const csvText = await apiFetch(`/api/customers/export.csv?${params.toString()}`);
        triggerDownload("customer_risk_queue.csv", csvText);
        flashOk.value = "File CSV antrean pelanggan berhasil diunduh.";
      } catch (e) {
        flashError.value = e.message;
      }
    }

    function triggerDownload(filename, content) {
      const blob = new Blob([content], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }

    async function submitBatchCsv() {
      busy.value = true;
      flashError.value = "";
      try {
        batchResults.value = await apiFetch("/api/batch/csv", {
          method: "POST",
          body: JSON.stringify({
            csv_text: batchCsvText.value,
            persist_customers: canManageData.value ? batchPersist.value : false,
          }),
        });
        flashOk.value = `Berhasil mengevaluasi ${batchResults.value.length} baris pelanggan.`;
        if (batchPersist.value) await loadDashboard();
      } catch (e) {
        flashError.value = e.message;
      } finally {
        busy.value = false;
      }
    }

    async function loadAdminData() {
      try {
        auditLogs.value = await apiFetch("/api/audit-logs?limit=80");
        if (user.value && user.value.role === "admin") {
          usersList.value = await apiFetch("/api/users");
        }
      } catch (e) {
        flashError.value = e.message;
      }
    }

    async function createStaffUser() {
      busy.value = true;
      flashError.value = "";
      try {
        const created = await apiFetch("/api/users", {
          method: "POST",
          body: JSON.stringify(newUser),
        });
        flashOk.value = `Akun '${created.username}' (${created.role}) berhasil ditambahkan.`;
        newUser.username = "";
        newUser.full_name = "";
        newUser.password = "";
        await Promise.all([loadAdminData(), loadAssignees()]);
      } catch (e) {
        flashError.value = e.message;
      } finally {
        busy.value = false;
      }
    }

    async function toggleUserActive(u) {
      try {
        await apiFetch(`/api/users/${u.id}/status`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !u.is_active }),
        });
        await Promise.all([loadAdminData(), loadAssignees()]);
      } catch (e) {
        flashError.value = e.message;
      }
    }

    async function switchTab(tabId) {
      activeTab.value = tabId;
      flashError.value = "";
      flashOk.value = "";
      if (tabId === "dashboard") await loadDashboard();
      if (tabId === "customers") await loadCustomers();
      if (tabId === "cases") await loadCases();
      if (tabId === "admin") await loadAdminData();
    }

    function mrrShare(val) {
      if (!summary.value || !summary.value.mrr_total) return "0.0";
      return ((val / summary.value.mrr_total) * 100).toFixed(1);
    }

    function riskBadgeClass(cat) {
      if (cat === "Tinggi") return "badge-high";
      if (cat === "Sedang") return "badge-mid";
      if (cat === "Rendah") return "badge-low";
      return "";
    }

    function caseBadgeClass(st) {
      if (st === "Retained") return "badge-low";
      if (st === "Churned") return "badge-high";
      if (st === "Contacted" || st === "Offer Sent") return "badge-mid";
      return "";
    }

    function formatTs(iso) {
      if (!iso) return "-";
      return iso.replace("T", " ").replace("Z", "");
    }

    onMounted(async () => {
      if (token.value) {
        try {
          user.value = await apiFetch("/api/auth/me");
          await loadInitialWorkspace();
        } catch (_) {
          logout();
        }
      }
    });

    return {
      user,
      activeTab,
      visibleTabs,
      busy,
      authError,
      flashError,
      flashOk,
      loginForm,
      summary,
      modelInfo,
      customers,
      custFilter,
      showAddCustomer,
      newCust,
      cases,
      caseFilter,
      caseStatuses,
      selectedCase,
      assignees,
      caseEdit,
      simForm,
      simTotalCharges,
      simResult,
      batchCsvText,
      batchPersist,
      batchResults,
      auditLogs,
      usersList,
      newUser,
      opt,
      addons,
      canManageData,
      fillDemo,
      handleLogin,
      logout,
      switchTab,
      loadDashboard,
      loadCustomers,
      loadCases,
      selectCase,
      allowedNextStatuses,
      quickOpenCase,
      jumpToCase,
      submitCaseUpdate,
      submitNewCustomer,
      applyPreset,
      submitSimulation,
      onCsvFileChange,
      downloadSampleCsv,
      downloadCustomerCsv,
      submitBatchCsv,
      loadAdminData,
      createStaffUser,
      toggleUserActive,
      mrrShare,
      riskBadgeClass,
      caseBadgeClass,
      formatTs,
    };
  },
}).mount("#app");
