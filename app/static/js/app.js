document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("extract-form");
    const notesField = document.getElementById("meeting-notes");
    const taskTableBody = document.getElementById("tasks-table-body");
    const taskCount = document.getElementById("task-count");
    const errorAlert = document.getElementById("error-alert");
    const successAlert = document.getElementById("success-alert");
    const extractButton = document.getElementById("extract-button");
    const buttonLabel = extractButton.querySelector(".button-label");
    const spinner = document.getElementById("extract-spinner");
    const loadingPanel = document.getElementById("loading-panel");
    const sampleButton = document.getElementById("load-sample-button");
    const clearButton = document.getElementById("clear-button");
    const notesCounter = document.getElementById("notes-counter");

    const sampleNotes = `
Monday planning recap:
- Alice will draft the project brief by Friday.
- Bob should review the budget and share comments by tomorrow.
- Priya will follow up with the client and confirm the timeline.
`.trim();
    const requestTimeoutMs = 30000;

    const setLoading = (isLoading) => {
        extractButton.disabled = isLoading;
        spinner.classList.toggle("d-none", !isLoading);
        loadingPanel.classList.toggle("d-none", !isLoading);
        buttonLabel.textContent = isLoading ? "Extracting..." : "Extract Tasks";
    };

    const showError = (message) => {
        errorAlert.textContent = message;
        errorAlert.classList.remove("d-none");
    };

    const showSuccess = (message) => {
        successAlert.textContent = message;
        successAlert.classList.remove("d-none");
    };

    const clearError = () => {
        errorAlert.textContent = "";
        errorAlert.classList.add("d-none");
    };

    const clearSuccess = () => {
        successAlert.textContent = "";
        successAlert.classList.add("d-none");
    };

    const updateCounter = () => {
        notesCounter.textContent = `${notesField.value.length} / ${notesField.maxLength || 12000} characters`;
    };

    const escapeHtml = (value) =>
        String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#39;");

    const renderEmptyState = (message) => {
        taskTableBody.innerHTML = `<tr><td colspan="4" class="text-secondary">${message}</td></tr>`;
        taskCount.textContent = "0 tasks";
    };

    const priorityClass = (priority) => {
        const normalized = String(priority || "").toLowerCase();
        if (normalized === "high") return "priority-high";
        if (normalized === "low") return "priority-low";
        return "priority-medium";
    };

    const renderTasks = (tasks) => {
        if (!Array.isArray(tasks) || tasks.length === 0) {
            renderEmptyState("No tasks were extracted from the notes.");
            return;
        }

        taskCount.textContent = `${tasks.length} task${tasks.length === 1 ? "" : "s"}`;
        taskTableBody.innerHTML = tasks
            .map(
                (task) => `
                    <tr>
                        <td>${escapeHtml(task.task_name || "") || "-"}</td>
                        <td>${escapeHtml(task.assignee || "") || "-"}</td>
                        <td><span class="priority-pill ${priorityClass(task.priority)}">${escapeHtml(task.priority || "Medium")}</span></td>
                        <td>${escapeHtml(task.deadline || "") || "-"}</td>
                    </tr>
                `,
            )
            .join("");
    };

    const parseErrorMessage = (response, rawBody) => {
        try {
            const contentType = response.headers.get("content-type") || "";
            if (contentType.includes("application/json") && rawBody) {
                const payload = JSON.parse(rawBody);
                if (typeof payload?.detail === "string") {
                    return payload.detail;
                }
                if (Array.isArray(payload?.detail)) {
                    return payload.detail
                        .map((item) => item?.msg || item?.message || JSON.stringify(item))
                        .join(" ");
                }
                if (typeof payload?.error === "string") {
                    return payload.error;
                }
            }

            return rawBody || `Request failed with status ${response.status}.`;
        } catch {
            return `Request failed with status ${response.status}.`;
        }
    };

    sampleButton.addEventListener("click", () => {
        notesField.value = sampleNotes;
        clearError();
        clearSuccess();
        updateCounter();
    });

    clearButton.addEventListener("click", () => {
        notesField.value = "";
        clearError();
        clearSuccess();
        renderEmptyState("No tasks extracted yet.");
        updateCounter();
        notesField.focus();
    });

    notesField.addEventListener("input", () => {
        updateCounter();
        if (notesField.value.trim()) {
            clearError();
        }
    });

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearError();
        clearSuccess();

        const notes = notesField.value.trim();
        if (!notes) {
            showError("Please enter meeting notes before extracting tasks.");
            renderEmptyState("No tasks extracted yet.");
            return;
        }

        setLoading(true);
        const controller = new AbortController();
        const timeoutId = window.setTimeout(() => controller.abort(), requestTimeoutMs);

        try {
            const response = await fetch("/extract", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ meeting_notes: notes }),
                signal: controller.signal,
            });

            const rawBody = await response.text();
            let payload = null;
            try {
                payload = rawBody ? JSON.parse(rawBody) : null;
            } catch {
                if (response.ok) {
                    throw new Error("Backend returned invalid JSON.");
                }
            }

            if (!response.ok) {
                throw new Error(parseErrorMessage(response, rawBody));
            }

            const tasks = Array.isArray(payload) ? payload : payload?.tasks;

            if (!Array.isArray(tasks)) {
                throw new Error("Backend returned an unexpected payload shape.");
            }

            renderTasks(tasks);
            showSuccess(`Successfully extracted ${tasks.length} task${tasks.length === 1 ? "" : "s"}.`);
        } catch (error) {
            if (error.name === "AbortError") {
                showError("The request timed out while waiting for the backend.");
            } else if (error instanceof TypeError) {
                showError("Unable to reach the backend. Check that FastAPI is running.");
            } else {
                showError(error.message || "An unexpected error occurred.");
            }
            renderEmptyState("Waiting for extracted tasks.");
        } finally {
            window.clearTimeout(timeoutId);
            setLoading(false);
        }
    });

    updateCounter();
    renderEmptyState("No tasks extracted yet.");
});
