/**
 * KORLANCE Online Examination Platform
 * Enterprise Interactive Examination Runner
 * Handles: Server-Synced 50-Min Timer, Question Navigation, Palette State, Autosave, Submission Modal
 */

class KorlanceExamRunner {
  constructor(config = {}) {
    this.attemptUuid = config.attemptUuid;
    this.csrfToken = config.csrfToken;
    this.initialRemainingSeconds = parseInt(config.remainingSeconds) || 1800; // 30 minutes = 1800s
    this.saveEndpoint = config.saveEndpoint || '/api/exam/save-answer/';
    this.submitEndpoint = config.submitEndpoint || '/exam/submit/';

    // Questions array loaded from server
    this.questions = config.questions || [];
    this.currentIndex = 0; // 0-indexed internally (1-50 in UI)

    // Elements
    this.timerDisplay = document.getElementById('examTimerDisplay');
    this.timerBox = document.getElementById('examTimerBox');
    this.questionNumberEl = document.getElementById('currentQuestionNumber');
    this.difficultyBadge = document.getElementById('currentDifficultyBadge');
    this.questionTextEl = document.getElementById('currentQuestionText');
    this.optionsContainer = document.getElementById('currentOptionsContainer');
    this.btnPrev = document.getElementById('btnPrevQuestion');
    this.btnSaveNext = document.getElementById('btnSaveNext');
    this.btnMarkReview = document.getElementById('btnMarkReview');
    this.btnClear = document.getElementById('btnClearResponse');
    this.btnSubmit = document.getElementById('btnSubmitExamSidebar') || document.getElementById('btnSubmitExamHeader');

    // Modal elements
    this.submitModal = document.getElementById('submitConfirmModal');
    this.modalAnswered = document.getElementById('modalAnsweredCount');
    this.modalUnanswered = document.getElementById('modalUnansweredCount');
    this.modalMarked = document.getElementById('modalMarkedCount');
    this.btnConfirmFinalSubmit = document.getElementById('btnConfirmFinalSubmit');
    this.btnCancelSubmit = document.getElementById('btnCancelSubmit');

    this.timerInterval = null;
    this.isSubmitting = false;
  }

  init() {
    this.renderQuestion(0);
    this.renderPalette();
    this.bindEvents();

    // If the fullscreen start gate modal is present, wait for user to click "Open in Full Screen & Start Examination"
    const gateModal = document.getElementById('fullscreenStartModal');
    if (!gateModal) {
      this.startCountdownTimer();
    }
    console.log('[KORLANCE EXAM] Runner initialized with ' + this.questions.length + ' questions.');
  }

  startCountdownTimer() {
    let remaining = this.initialRemainingSeconds;

    const updateDisplay = () => {
      if (remaining <= 0) {
        clearInterval(this.timerInterval);
        this.timerDisplay.textContent = '00:00';
        this.autoSubmitExam();
        return;
      }

      const minutes = Math.floor(remaining / 60);
      const seconds = remaining % 60;
      const formatted = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
      this.timerDisplay.textContent = formatted;

      // Pulse warning if under 5 minutes (300s)
      if (remaining <= 300) {
        this.timerBox.classList.add('timer-warning');
      }

      remaining--;
    };

    updateDisplay();
    this.timerInterval = setInterval(updateDisplay, 1000);
  }

  renderQuestion(index) {
    if (index < 0 || index >= this.questions.length) return;
    this.currentIndex = index;
    const q = this.questions[index];

    // Mark as visited locally
    if (!q.is_visited) {
      q.is_visited = true;
      this.saveAnswerState(q.question_id, q.selected_option, q.is_marked_for_review, true);
    }

    // Update Header & Badge
    this.questionNumberEl.textContent = `Question ${index + 1} of ${this.questions.length}`;
    this.difficultyBadge.textContent = q.difficulty;
    this.difficultyBadge.className = `badge-difficulty-${q.difficulty.toLowerCase()}`;

    // Update Question text with smooth fade transition
    this.questionTextEl.style.opacity = '0';
    this.optionsContainer.style.opacity = '0';
    setTimeout(() => {
      this.questionTextEl.textContent = q.question_text;
      this.questionTextEl.style.opacity = '1';
      this.optionsContainer.style.opacity = '1';
    }, 40);

    // Render Options
    this.optionsContainer.innerHTML = '';
    const letters = ['A', 'B', 'C', 'D'];
    const optionsText = [q.option_a, q.option_b, q.option_c, q.option_d];

    letters.forEach((letter, i) => {
      const card = document.createElement('div');
      card.className = `option-card ${q.selected_option === letter ? 'selected' : ''}`;
      card.dataset.option = letter;

      card.innerHTML = `
        <div class="option-letter">${letter}</div>
        <div class="option-text">${this.escapeHtml(optionsText[i])}</div>
      `;

      card.addEventListener('click', () => {
        // Toggle selection
        this.optionsContainer.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
        card.classList.add('selected');
        q.selected_option = letter;
        this.updatePaletteButton(index);
        this.updateSummaryCounts();
        this.saveAnswerState(q.question_id, q.selected_option, q.is_marked_for_review, true);
      });

      this.optionsContainer.appendChild(card);
    });

    // Update button states
    this.btnPrev.disabled = (index === 0);
    this.btnPrev.style.opacity = (index === 0) ? '0.5' : '1';

    // Highlight in palette
    document.querySelectorAll('.palette-btn').forEach((btn, idx) => {
      if (idx === index) {
        btn.classList.add('current-active');
      } else {
        btn.classList.remove('current-active');
      }
    });
  }

  renderPalette() {
    const paletteGrid = document.getElementById('examPaletteGrid');
    if (!paletteGrid) return;
    paletteGrid.innerHTML = '';

    this.questions.forEach((q, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.id = `paletteBtn_${idx}`;
      btn.className = `palette-btn ${this.calculateStatusClass(q)}`;
      btn.textContent = idx + 1;

      btn.addEventListener('click', () => {
        this.renderQuestion(idx);
      });

      paletteGrid.appendChild(btn);
    });

    this.updateSummaryCounts();
  }

  updatePaletteButton(idx) {
    const btn = document.getElementById(`paletteBtn_${idx}`);
    if (btn) {
      const q = this.questions[idx];
      btn.className = `palette-btn ${this.calculateStatusClass(q)} ${idx === this.currentIndex ? 'current-active' : ''}`;
    }
  }

  calculateStatusClass(q) {
    // Official requirement:
    // Green: Answered
    // Red: Not Answered (visited, no answer)
    // Purple: Marked for Review (no answer)
    // Purple-green: Answered and Marked for Review
    // Grey: Not Visited
    if (!q.is_visited) return 'status-grey';
    if (q.selected_option && q.is_marked_for_review) return 'status-purple-green';
    if (q.is_marked_for_review) return 'status-purple';
    if (q.selected_option) return 'status-green';
    return 'status-red';
  }

  updateSummaryCounts() {
    let answered = 0;
    let notAnswered = 0;
    let marked = 0;
    let answeredMarked = 0;
    let notVisited = 0;

    this.questions.forEach(q => {
      if (!q.is_visited) {
        notVisited++;
      } else if (q.selected_option && q.is_marked_for_review) {
        answeredMarked++;
        answered++;
      } else if (q.is_marked_for_review) {
        marked++;
      } else if (q.selected_option) {
        answered++;
      } else {
        notAnswered++;
      }
    });

    const elAns = document.getElementById('legendCountAnswered');
    const elNotAns = document.getElementById('legendCountNotAnswered');
    const elMark = document.getElementById('legendCountMarked');
    const elAnsMark = document.getElementById('legendCountAnsMarked');
    const elNotVis = document.getElementById('legendCountNotVisited');

    if (elAns) elAns.textContent = answered;
    if (elNotAns) elNotAns.textContent = notAnswered;
    if (elMark) elMark.textContent = marked;
    if (elAnsMark) elAnsMark.textContent = answeredMarked;
    if (elNotVis) elNotVis.textContent = notVisited;

    // Update dynamic progress bar
    const totalAnswered = answered + answeredMarked;
    const progressBar = document.getElementById('examProgressBar');
    const progressCount = document.getElementById('progressAnsweredCount');
    if (progressBar) {
      const pct = Math.max(2, (totalAnswered / this.questions.length) * 100);
      progressBar.style.width = `${pct}%`;
    }
    if (progressCount) {
      progressCount.textContent = totalAnswered;
    }
  }

  bindEvents() {
    // Previous button
    this.btnPrev.addEventListener('click', () => {
      if (this.currentIndex > 0) {
        this.renderQuestion(this.currentIndex - 1);
      }
    });

    // Save & Next button
    this.btnSaveNext.addEventListener('click', () => {
      const q = this.questions[this.currentIndex];
      this.saveAnswerState(q.question_id, q.selected_option, q.is_marked_for_review, true);
      this.updatePaletteButton(this.currentIndex);
      this.updateSummaryCounts();

      if (this.currentIndex < this.questions.length - 1) {
        this.renderQuestion(this.currentIndex + 1);
      } else {
        this.showSubmitModal();
      }
    });

    // Mark for Review & Next button
    this.btnMarkReview.addEventListener('click', () => {
      const q = this.questions[this.currentIndex];
      q.is_marked_for_review = !q.is_marked_for_review;
      this.saveAnswerState(q.question_id, q.selected_option, q.is_marked_for_review, true);
      this.updatePaletteButton(this.currentIndex);
      this.updateSummaryCounts();

      if (this.currentIndex < this.questions.length - 1) {
        this.renderQuestion(this.currentIndex + 1);
      }
    });

    // Clear Response button
    this.btnClear.addEventListener('click', () => {
      const q = this.questions[this.currentIndex];
      q.selected_option = '';
      this.optionsContainer.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
      this.saveAnswerState(q.question_id, '', q.is_marked_for_review, true);
      this.updatePaletteButton(this.currentIndex);
      this.updateSummaryCounts();
    });

    // Submit Examination button
    if (this.btnSubmit) {
      this.btnSubmit.addEventListener('click', () => {
        this.showSubmitModal();
      });
    }

    // Modal Cancel
    if (this.btnCancelSubmit) {
      this.btnCancelSubmit.addEventListener('click', () => {
        this.submitModal.classList.remove('active');
        this.submitModal.style.setProperty('display', 'none', 'important');
      });
    }

    // Modal Final Submit
    if (this.btnConfirmFinalSubmit) {
      this.btnConfirmFinalSubmit.addEventListener('click', () => {
        this.executeFinalSubmission('manual');
      });
    }
  }

  async saveAnswerState(questionId, selectedOption, isMarkedForReview, isVisited) {
    try {
      await fetch(this.saveEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.csrfToken,
        },
        body: JSON.stringify({
          attempt_uuid: this.attemptUuid,
          question_id: questionId,
          selected_option: selectedOption,
          is_marked_for_review: isMarkedForReview,
          is_visited: isVisited
        })
      });
    } catch (err) {
      console.warn('[KORLANCE EXAM] Autosave network retry failed:', err);
    }
  }

  showSubmitModal() {
    let answered = 0;
    let unanswered = 0;
    let marked = 0;

    this.questions.forEach(q => {
      if (q.selected_option) answered++;
      else unanswered++;
      if (q.is_marked_for_review) marked++;
    });

    if (this.modalAnswered) this.modalAnswered.textContent = answered;
    if (this.modalUnanswered) this.modalUnanswered.textContent = unanswered;
    if (this.modalMarked) this.modalMarked.textContent = marked;

    this.submitModal.classList.add('active');
    this.submitModal.style.setProperty('display', 'flex', 'important');
  }

  autoSubmitExam() {
    if (this.isSubmitting) return;
    this.isSubmitting = true;
    alert('Your 30-minute examination time has expired. The examination will now be automatically submitted and evaluated.');
    this.executeFinalSubmission('auto_timer');
  }

  executeFinalSubmission(type = 'manual') {
    if (this.isSubmitting && type !== 'auto_timer') return;
    this.isSubmitting = true;

    // Provide instant responsive feedback on UI
    if (this.btnConfirmFinalSubmit) {
      this.btnConfirmFinalSubmit.disabled = true;
      this.btnConfirmFinalSubmit.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span> Submitting & Evaluating...';
    }
    if (this.btnCancelSubmit) {
      this.btnCancelSubmit.disabled = true;
    }

    // Create and submit form
    const form = document.createElement('form');
    form.method = 'POST';
    form.action = this.submitEndpoint;

    const csrfInput = document.createElement('input');
    csrfInput.type = 'hidden';
    csrfInput.name = 'csrfmiddlewaretoken';
    csrfInput.value = this.csrfToken;
    form.appendChild(csrfInput);

    const typeInput = document.createElement('input');
    typeInput.type = 'hidden';
    typeInput.name = 'submission_type';
    typeInput.value = type;
    form.appendChild(typeInput);

    document.body.appendChild(form);
    form.submit();
  }

  escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
}

