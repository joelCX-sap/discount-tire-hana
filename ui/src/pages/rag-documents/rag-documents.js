/* RAG Documents UI5 components */
import "@ui5/webcomponents/dist/Label.js";
import "@ui5/webcomponents/dist/Panel.js";
import "@ui5/webcomponents/dist/Title.js";
import "@ui5/webcomponents/dist/MessageStrip.js";
import "@ui5/webcomponents/dist/Dialog.js";
import "@ui5/webcomponents/dist/BusyIndicator.js";

import { apiService } from "../../services/api.js";

let selectedFile = null;

export default function initRagDocumentsPage() {
  console.log("RAG Documents page initialized");

  // Get DOM elements
  const fileUpload = document.getElementById("file-upload");
  const uploadButton = document.getElementById("upload-button");
  const refreshDbStatsButton = document.getElementById("refresh-db-stats-button");
  const refreshDocsButton = document.getElementById("refresh-docs-button");
  const clearDbButton = document.getElementById("clear-db-button");

  // Initialize event listeners
  if (fileUpload) {
    fileUpload.addEventListener("change", handleFileSelect);
  }

  if (uploadButton) {
    uploadButton.addEventListener("click", handleUpload);
  }

  if (refreshDbStatsButton) {
    refreshDbStatsButton.addEventListener("click", loadDatabaseStats);
  }

  if (refreshDocsButton) {
    refreshDocsButton.addEventListener("click", loadDocumentsList);
  }

  if (clearDbButton) {
    clearDbButton.addEventListener("click", handleClearDatabase);
  }

  // Load initial data
  loadDatabaseStats();
  loadDocumentsList();
}

function handleFileSelect(event) {
  const fileInput = event.target;
  const file = fileInput.files[0];
  const fileInfo = document.getElementById("file-info");
  const fileName = document.getElementById("file-name");
  const fileSize = document.getElementById("file-size");
  const uploadButton = document.getElementById("upload-button");

  if (file) {
    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = `Size: ${(file.size / 1024).toFixed(2)} KB`;
    fileInfo.style.display = "block";
    uploadButton.disabled = false;
  } else {
    selectedFile = null;
    fileInfo.style.display = "none";
    uploadButton.disabled = true;
  }
}

async function handleUpload() {
  if (!selectedFile) {
    showMessage("Please select a file first.", "Warning");
    return;
  }

  const uploadButton = document.getElementById("upload-button");
  const uploadProgress = document.getElementById("upload-progress");
  const fileUpload = document.getElementById("file-upload");

  // Show loading state
  uploadButton.disabled = true;
  uploadButton.loading = true;
  uploadProgress.style.display = "block";

  try {
    // Create FormData
    const formData = new FormData();
    formData.append("file", selectedFile);

    // Upload document
    const response = await apiService.ragUploadDocument(formData);

    // Show success message
    showMessage(`✅ ${response.message}`, "Success");

    // Clear file selection
    fileUpload.value = "";
    selectedFile = null;
    document.getElementById("file-info").style.display = "none";

    // Reload stats and documents list
    await loadDatabaseStats();
    await loadDocumentsList();

  } catch (error) {
    console.error("Error uploading document:", error);
    showMessage(`❌ Error uploading document: ${error.message}`, "Negative");
  } finally {
    uploadButton.disabled = false;
    uploadButton.loading = false;
    uploadProgress.style.display = "none";
  }
}

async function loadDatabaseStats() {
  const refreshButton = document.getElementById("refresh-db-stats-button");
  const statsContent = document.getElementById("db-stats-content");

  refreshButton.loading = true;

  try {
    const stats = await apiService.ragGetStats();

    statsContent.innerHTML = `
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-top: 1rem">
        <div style="padding: 1.5rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 12px; text-align: center; color: white; box-shadow: 0 4px 6px rgba(0,0,0,0.1)">
          <div style="font-size: 2.5rem; font-weight: bold">${stats.total_chunks}</div>
          <div style="margin-top: 0.5rem; opacity: 0.9">Total Chunks</div>
        </div>
        <div style="padding: 1.5rem; background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); border-radius: 12px; text-align: center; color: white; box-shadow: 0 4px 6px rgba(0,0,0,0.1)">
          <div style="font-size: 2.5rem; font-weight: bold">${stats.unique_files}</div>
          <div style="margin-top: 0.5rem; opacity: 0.9">Unique Files</div>
        </div>
      </div>
    `;

    if (stats.files_info && stats.files_info.length > 0) {
      const filesDiv = document.createElement("div");
      filesDiv.style.marginTop = "1.5rem";

      const filesTitle = document.createElement("div");
      filesTitle.style.fontWeight = "bold";
      filesTitle.style.marginBottom = "1rem";
      filesTitle.style.fontSize = "1.1rem";
      filesTitle.textContent = "📄 Processed Files in Database:";
      filesDiv.appendChild(filesTitle);

      const table = document.createElement("div");
      table.style.display = "grid";
      table.style.gap = "0.75rem";

      stats.files_info.forEach(file => {
        const fileRow = document.createElement("div");
        fileRow.style.padding = "1rem";
        fileRow.style.backgroundColor = "#f8f9fa";
        fileRow.style.borderRadius = "8px";
        fileRow.style.border = "1px solid #e0e0e0";
        fileRow.style.display = "grid";
        fileRow.style.gridTemplateColumns = "1fr auto";
        fileRow.style.alignItems = "center";
        fileRow.style.gap = "1rem";

        const fileDetails = document.createElement("div");
        fileDetails.innerHTML = `
          <div style="font-weight: 600; margin-bottom: 0.25rem">${file.filename}</div>
          <div style="font-size: 0.85rem; color: #666">
            ${file.chunks} chunks • Last updated: ${new Date(file.last_updated).toLocaleString()}
          </div>
        `;

        const badge = document.createElement("div");
        badge.style.padding = "0.25rem 0.75rem";
        badge.style.backgroundColor = "#4caf50";
        badge.style.color = "white";
        badge.style.borderRadius = "12px";
        badge.style.fontSize = "0.85rem";
        badge.style.fontWeight = "bold";
        badge.textContent = "✓ Indexed";

        fileRow.appendChild(fileDetails);
        fileRow.appendChild(badge);
        table.appendChild(fileRow);
      });

      filesDiv.appendChild(table);
      statsContent.appendChild(filesDiv);
    }

  } catch (error) {
    console.error("Error loading stats:", error);
    statsContent.innerHTML = `<ui5-message-strip design="Negative">Error loading statistics: ${error.message}</ui5-message-strip>`;
  } finally {
    refreshButton.loading = false;
  }
}

async function loadDocumentsList() {
  const refreshButton = document.getElementById("refresh-docs-button");
  const documentsList = document.getElementById("documents-list");

  refreshButton.loading = true;

  try {
    const response = await apiService.ragListDocuments();
    const documents = response.documents || [];

    if (documents.length === 0) {
      documentsList.innerHTML = `
        <ui5-message-strip design="Information">
          No documents available for download yet. Upload documents to get started.
        </ui5-message-strip>
      `;
      return;
    }

    documentsList.innerHTML = `
      <div style="margin-top: 1rem; display: grid; gap: 0.75rem">
        ${documents.map(doc => `
          <div style="padding: 1rem; background-color: #fff; border: 1px solid #e0e0e0; border-radius: 8px; display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 1rem">
            <div>
              <div style="font-weight: 600; margin-bottom: 0.25rem">📄 ${doc.filename}</div>
              <div style="font-size: 0.85rem; color: #666">${doc.size_kb} KB</div>
            </div>
            <ui5-button 
              icon="download" 
              design="Transparent"
              data-filename="${doc.filename}"
              class="download-doc-btn">
              Download
            </ui5-button>
          </div>
        `).join('')}
      </div>
    `;

    // Add event listeners to download buttons
    document.querySelectorAll('.download-doc-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const filename = e.target.getAttribute('data-filename');
        handleDownloadDocument(filename);
      });
    });

  } catch (error) {
    console.error("Error loading documents:", error);
    documentsList.innerHTML = `<ui5-message-strip design="Negative">Error loading documents: ${error.message}</ui5-message-strip>`;
  } finally {
    refreshButton.loading = false;
  }
}

async function handleDownloadDocument(filename) {
  try {
    const blob = await apiService.ragDownloadDocument(filename);
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
    showMessage(`Downloaded: ${filename}`, "Success");
  } catch (error) {
    console.error("Error downloading document:", error);
    showMessage(`Error downloading document: ${error.message}`, "Negative");
  }
}

function handleClearDatabase() {
  const dialog = document.getElementById("confirm-dialog");
  const confirmMessage = document.getElementById("confirm-message");
  const confirmYes = document.getElementById("confirm-yes");
  const confirmNo = document.getElementById("confirm-no");

  confirmMessage.textContent = "Are you sure you want to clear all documents from the database? This action cannot be undone.";

  // Remove old listeners
  const newConfirmYes = confirmYes.cloneNode(true);
  const newConfirmNo = confirmNo.cloneNode(true);
  confirmYes.parentNode.replaceChild(newConfirmYes, confirmYes);
  confirmNo.parentNode.replaceChild(newConfirmNo, confirmNo);

  // Add new listeners
  newConfirmYes.addEventListener("click", async () => {
    dialog.open = false;
    await executeClearDatabase();
  });

  newConfirmNo.addEventListener("click", () => {
    dialog.open = false;
  });

  dialog.open = true;
}

async function executeClearDatabase() {
  const clearButton = document.getElementById("clear-db-button");
  clearButton.loading = true;
  clearButton.disabled = true;

  try {
    const response = await apiService.ragClearDatabase();
    showMessage(`✅ ${response.message}`, "Success");

    // Reload stats and documents list
    await loadDatabaseStats();
    await loadDocumentsList();

  } catch (error) {
    console.error("Error clearing database:", error);
    showMessage(`❌ Error clearing database: ${error.message}`, "Negative");
  } finally {
    clearButton.loading = false;
    clearButton.disabled = false;
  }
}

function showMessage(message, type = "Information") {
  const messageStrip = document.createElement("ui5-message-strip");
  messageStrip.design = type;
  messageStrip.textContent = message;
  messageStrip.style.marginTop = "1rem";
  messageStrip.style.marginBottom = "1rem";

  const container = document.querySelector(".rag-documents-container");
  container.insertBefore(messageStrip, container.children[1]);

  setTimeout(() => {
    messageStrip.remove();
  }, 5000);
}
