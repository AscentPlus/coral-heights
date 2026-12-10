/**
 * Hotel Coral Heights — Site JavaScript
 * ─────────────────────────────────────
 * Alpine.js CSP-safe component registrations,
 * scroll-reveal animations, staggered children reveal,
 * and parallax background handling.
 */

/* ── Preserve scroll position across page refreshes ─────── */
(() => {
  const STORAGE_KEY = 'ch_reload_scroll';

  const saveScroll = () => {
    try {
      sessionStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ path: window.location.pathname, y: window.scrollY || window.pageYOffset || 0 })
      );
    } catch (e) {
      // Ignore storage errors
    }
  };

  window.addEventListener('pagehide', saveScroll);
  window.addEventListener('beforeunload', saveScroll);

  const navEntry = performance.getEntriesByType && performance.getEntriesByType('navigation')[0];
  const isReload = navEntry
    ? navEntry.type === 'reload'
    : !!(window.performance && window.performance.navigation && window.performance.navigation.type === 1);

  if (isReload) {
    let targetY = null;
    try {
      const raw = sessionStorage.getItem(STORAGE_KEY);
      if (raw) {
        const saved = JSON.parse(raw);
        if (saved && saved.path === window.location.pathname && typeof saved.y === 'number' && saved.y > 0) {
          targetY = saved.y;
        }
      }
    } catch (e) {
      targetY = null;
    }

    if (targetY !== null) {
      if ('scrollRestoration' in window.history) {
        window.history.scrollRestoration = 'manual';
      }
      const restore = () => {
        window.scrollTo({ top: targetY, left: 0, behavior: 'instant' });
      };
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', restore, { once: true });
      } else {
        restore();
      }
      window.addEventListener('load', () => {
        if (Math.abs((window.scrollY || 0) - targetY) > 10) {
          restore();
        }
        if ('scrollRestoration' in window.history) {
          window.history.scrollRestoration = 'auto';
        }
      }, { once: true });
    }
  }
})();

/* ── Alpine.js Named Components (CSP-safe) ───────────────── */

document.addEventListener('alpine:init', () => {

  // Helper to format dates from YYYY-MM-DD to DD-MM-YYYY
  function formatDateDMY(dateStr) {
    if (!dateStr) return '';
    const str = String(dateStr).trim();
    const match = str.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/);
    if (match) {
      const day = match[3].padStart(2, '0');
      const month = match[2].padStart(2, '0');
      const year = match[1];
      return `${day}-${month}-${year}`;
    }
    return str;
  }

  // Mobile-only fullscreen portrait intro overlay
  Alpine.data('mobileIntroVideo', () => ({
    fading: false,
    dismissed: false,

    init() {
      const isMobile = window.matchMedia('(max-width: 767px)').matches;
      if (!isMobile) {
        this.dismissImmediate();
        return;
      }

      // Show only once per browser session (skip on reloads and internal navigation)
      let alreadySeen = false;
      try {
        alreadySeen = window.sessionStorage.getItem('mobileIntroSeen') === '1';
      } catch (e) {
        alreadySeen = false;
      }

      const isInternalNav =
        document.referrer &&
        document.referrer.startsWith(window.location.origin);

      if (alreadySeen || isInternalNav) {
        this.dismissImmediate();
        return;
      }

      try {
        window.sessionStorage.setItem('mobileIntroSeen', '1');
      } catch (e) {
        // Ignore storage errors in restricted browsing modes
      }

      document.body.classList.add('mobile-intro-lock');

      const video = this.$refs.video;
      if (video && video.dataset.src) {
        video.muted = true;
        video.src = video.dataset.src;
        const playPromise = video.play();
        if (playPromise && typeof playPromise.catch === 'function') {
          playPromise.catch(() => {});
        }
      }
    },

    get overlayClasses() {
      if (this.dismissed) return 'is-dismissed';
      if (this.fading) return 'is-fading';
      return '';
    },

    dismissImmediate() {
      this.dismissed = true;
      document.body.classList.remove('mobile-intro-lock');
      if (this.$refs.video) {
        this.$refs.video.pause();
      }
    },

    dismiss() {
      if (this.fading || this.dismissed) return;
      this.fading = true;
      document.body.classList.remove('mobile-intro-lock');
      if (this.$refs.video) {
        this.$refs.video.pause();
      }

      window.setTimeout(() => {
        this.dismissed = true;
      }, 350);
    }
  }));

  // Hero video: ambient autoplay (muted), respect reduced-motion & data-saver, pause on scroll-away / tab-hidden
  Alpine.data('heroVideo', () => ({
    _observer: null,

    init() {
      const video = this.$refs.video;
      if (!video) return;

      video.muted = true;

      // Respect reduced-motion and data-saver
      const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      const saveData = !!(navigator.connection && navigator.connection.saveData);

      if (prefersReducedMotion || saveData) {
        video.pause();
        return;
      }

      // Ambient muted playback
      const playPromise = video.play();
      if (playPromise && typeof playPromise.catch === 'function') {
        playPromise.catch(() => {});
      }

      // IntersectionObserver: pause when hero is <25% visible
      if (typeof IntersectionObserver !== 'undefined') {
        this._observer = new IntersectionObserver((entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              video.play().catch(() => {});
            } else {
              video.pause();
            }
          });
        }, { threshold: 0.25 });
        this._observer.observe(this.$el);
      }

      // Pause on tab hidden, resume on visible
      document.addEventListener('visibilitychange', () => {
        if (!this.$refs.video) return;
        if (document.hidden) {
          this.$refs.video.pause();
        } else {
          video.play().catch(() => {});
        }
      });
    },

    destroy() {
      if (this._observer) {
        this._observer.disconnect();
        this._observer = null;
      }
    }
  }));

  // Navigation bar: scroll-aware + mobile menu toggle
  Alpine.data('navState', () => ({
    scrolled: false,
    mobileOpen: false,

    init() {
      const updateScroll = () => {
        this.scrolled = (window.pageYOffset || document.documentElement.scrollTop) > 50;
      };
      window.addEventListener('scroll', updateScroll, { passive: true });
      updateScroll();
    },

    get navClasses() {
      return this.scrolled ? 'nav-solid' : '';
    },

    get isMobileClosed() {
      return !this.mobileOpen;
    },

    toggleMobile() {
      this.mobileOpen = !this.mobileOpen;
    },

    closeMobile() {
      this.mobileOpen = false;
    }
  }));

  // Check-availability widget with stepper controls & real API integration
  Alpine.data('availabilityWidget', () => ({
    checkin: '',
    checkout: '',
    roomType: '',
    adults: 2,
    children: 0,
    selectedMaxOccupancy: 6,
    guestsOpen: false,
    showResults: false,
    resultPrice: 0,
    resultAvail: 0,
    selectedRoomName: '',
    loading: false,
    errorMessage: '',

    init() {
      const today = new Date();
      const tomorrow = new Date(today);
      tomorrow.setDate(tomorrow.getDate() + 1);

      const formatDate = (d) => {
        const year = d.getFullYear();
        const month = String(d.getMonth() + 1).padStart(2, '0');
        const day = String(d.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
      };

      const todayStr = formatDate(today);
      const tomorrowStr = formatDate(tomorrow);

      this.$nextTick(() => {
        const checkinEl = document.getElementById('checkin');
        const checkoutEl = document.getElementById('checkout');
        const selectEl = document.getElementById('room-type');

        if (checkinEl) {
          checkinEl.min = todayStr;
          if (!this.checkin) {
            this.checkin = checkinEl.value || todayStr;
          }
        } else if (!this.checkin) {
          this.checkin = todayStr;
        }

        if (checkoutEl) {
          checkoutEl.min = tomorrowStr;
          if (!this.checkout) {
            this.checkout = checkoutEl.value || tomorrowStr;
          }
        } else if (!this.checkout) {
          this.checkout = tomorrowStr;
        }

        if (selectEl) {
          this.roomType = selectEl.value || '';
          const selectedOpt = selectEl.options[selectEl.selectedIndex];
          const maxOcc = selectedOpt ? parseInt(selectedOpt.dataset.maxOccupancy, 10) : 0;
          if (maxOcc > 0) this.selectedMaxOccupancy = maxOcc;
        }
      });
    },

    setCheckin() {
      this.checkin = this.$event.target.value;
      this.showResults = false;
    },
    setCheckout() {
      this.checkout = this.$event.target.value;
      this.showResults = false;
    },

    onRoomTypeChange() {
      const selectEl = document.getElementById('room-type');
      if (selectEl) {
        this.roomType = selectEl.value;
        const selectedOpt = selectEl.options[selectEl.selectedIndex];
        const maxOcc = selectedOpt ? parseInt(selectedOpt.dataset.maxOccupancy, 10) : 0;
        this.selectedMaxOccupancy = maxOcc > 0 ? maxOcc : 6;
        if (this.adults + this.children > this.selectedMaxOccupancy) {
          if (this.adults > this.selectedMaxOccupancy) {
            this.adults = Math.max(1, this.selectedMaxOccupancy);
            this.children = 0;
          } else {
            this.children = Math.max(0, this.selectedMaxOccupancy - this.adults);
          }
        }
      }
      this.showResults = false;
      this.errorMessage = '';
    },

    get checkinText() {
      return formatDateDMY(this.checkin) || 'Selected dates';
    },

    get checkoutText() {
      return formatDateDMY(this.checkout) || 'Selected dates';
    },

    get guestsSummary() {
      return `${this.adults} Adults · ${this.children} Kids`;
    },

    get hasMultipleAdults() {
      return this.adults > 1;
    },

    get hasChildren() {
      return this.children > 0;
    },

    get hasMultipleChildren() {
      return this.children > 1;
    },

    get formattedPrice() {
      if (!this.resultPrice) return '0';
      const num = typeof this.resultPrice === 'number' ? this.resultPrice : parseFloat(this.resultPrice);
      return isNaN(num) ? '0' : num.toLocaleString('en-IN');
    },

    get availabilityText() {
      if (!this.resultAvail || this.resultAvail <= 0) {
        return 'Room type unavailable for these dates';
      }
      return `${this.resultAvail} room${this.resultAvail > 1 ? 's' : ''} available`;
    },

    get availabilityBadgeClasses() {
      if (!this.resultAvail || this.resultAvail <= 0) {
        return 'px-3 py-1 bg-rose-100 text-rose-800 text-xs font-semibold rounded-full border border-rose-300';
      }
      return 'px-3 py-1 bg-emerald-100 text-emerald-800 text-xs font-semibold rounded-full border border-emerald-300';
    },

    get resultsClasses() {
      return (this.showResults && !this.errorMessage) ? 'open mt-8 pt-8 border-t border-gray-100' : '';
    },

    get isNotLoading() {
      return !this.loading;
    },

    get isLoading() {
      return this.loading;
    },

    get hasErrorMessage() {
      return !!this.errorMessage;
    },

    get isReserveDisabled() {
      return !this.resultAvail || this.resultAvail <= 0;
    },

    get reserveButtonClasses() {
      const base = 'btn-gold px-8 py-3 bg-gold text-teal-950 font-bold rounded-lg tracking-wide whitespace-nowrap focus:outline-none focus:ring-4 focus:ring-gold/30 shadow-md transition-all';
      if (!this.resultAvail || this.resultAvail <= 0) {
        return `${base} opacity-50 cursor-not-allowed hover:bg-gold`;
      }
      return `${base} hover:bg-gold-light`;
    },

    reserveNow() {
      if (this.isReserveDisabled) return;
      const params = new URLSearchParams({
        room_type: this.roomType || '',
        check_in: this.checkin || '',
        check_out: this.checkout || '',
        adults: this.adults || 2,
        children: this.children || 0
      });
      window.location.href = `/booking/?${params.toString()}`;
    },

    async checkAvailability() {
      this.errorMessage = '';
      
      const checkinEl = document.getElementById('checkin');
      const checkoutEl = document.getElementById('checkout');
      const selectEl = document.getElementById('room-type');

      if (!this.checkin && checkinEl && checkinEl.value) {
        this.checkin = checkinEl.value;
      }
      if (!this.checkout && checkoutEl && checkoutEl.value) {
        this.checkout = checkoutEl.value;
      }
      if (!this.roomType && selectEl && selectEl.value) {
        this.roomType = selectEl.value;
      }

      if (!this.checkin || !this.checkout || !this.roomType) {
        this.errorMessage = 'Please select dates and a room type.';
        this.showResults = false;
        return;
      }

      this.loading = true;

      try {
        const params = new URLSearchParams({
          room_type: this.roomType,
          check_in: this.checkin,
          check_out: this.checkout,
          adults: this.adults,
          children: this.children
        });
        const res = await fetch(`/availability/check/?${params.toString()}`);
        const data = await res.json();

        if (!res.ok) {
          this.errorMessage = data.error || 'Something went wrong, please try again.';
          this.showResults = false;
        } else {
          this.resultPrice = data.price_per_night;
          this.resultAvail = data.count;
          this.selectedRoomName = data.room_type_name;
          this.showResults = true;
        }
      } catch (err) {
        this.errorMessage = 'Something went wrong, please try again.';
        this.showResults = false;
      } finally {
        this.loading = false;
      }
    },

    incrementAdults() {
      const maxLimit = this.selectedMaxOccupancy || 6;
      if (this.adults < maxLimit && (this.adults + this.children) < maxLimit) {
        this.adults++;
      }
    },
    decrementAdults() {
      if (this.adults > 1) this.adults--;
    },
    incrementChildren() {
      const maxLimit = this.selectedMaxOccupancy || 4;
      if (this.children < 4 && (this.adults + this.children) < maxLimit) {
        this.children++;
      }
    },
    decrementChildren() {
      if (this.children > 0) this.children--;
    },
    toggleGuests() {
      this.guestsOpen = !this.guestsOpen;
    },
    closeGuests() {
      this.guestsOpen = false;
    }
  }));


  // Dedicated Booking Page component (CSP-safe)
  Alpine.data('bookingPage', () => ({
    step: 'details', // 'details' | 'otp' | 'payment' | 'confirmed'
    guestName: '',
    phone: '',
    email: '',
    code: '',
    cooldown: 0,
    cooldownTimer: null,
    loading: false,
    errorMessage: '',
    bookingData: null,
    paymentToken: '',
    debugOtp: '',
    receiptUrl: '',
    receiptPdfUrl: '',
    receiptDownloaded: false,

    // Reservation state
    roomTypeSlug: '',
    roomTypeName: '',
    checkin: '',
    checkout: '',
    adults: 2,
    children: 0,
    pricePerNight: 0,
    nights: 1,
    totalAmount: '0.00',
    isAvailable: true,

    init() {
      const ds = this.$el.dataset;
      const urlParams = new URLSearchParams(window.location.search);

      this.roomTypeSlug = ds.roomTypeSlug || urlParams.get('room_type') || '';
      this.roomTypeName = ds.roomTypeName || '';
      this.checkin = ds.checkin || urlParams.get('check_in') || '';
      this.checkout = ds.checkout || urlParams.get('check_out') || '';
      this.adults = parseInt(ds.adults || urlParams.get('adults') || '2', 10);
      this.children = parseInt(ds.children || urlParams.get('children') || '0', 10);
      this.pricePerNight = parseFloat(ds.pricePerNight || '0');
      this.nights = parseInt(ds.nights || '1', 10);
      this.totalAmount = ds.totalAmount || '0.00';
      this.isAvailable = ds.isAvailable !== 'false';
      if (ds.errorMessage) {
        this.errorMessage = ds.errorMessage;
      }

      if ((!this.totalAmount || this.totalAmount === '0.00') && this.pricePerNight > 0) {
        this.totalAmount = (this.pricePerNight * this.nights).toFixed(2);
      }
    },

    setGuestName() {
      this.guestName = this.$event.target.value;
    },
    setPhone() {
      const cleaned = this.$event.target.value.replace(/[^0-9]/g, '').slice(0, 10);
      this.$event.target.value = cleaned;
      this.phone = cleaned;
    },
    setEmail() {
      this.email = this.$event.target.value;
    },
    setCode() {
      this.code = this.$event.target.value;
    },

    goToDetails() {
      this.step = 'details';
    },

    get isDetailsStep() {
      return this.step === 'details';
    },
    get isOtpStep() {
      return this.step === 'otp';
    },
    get isPaymentStep() {
      return this.step === 'payment';
    },
    get isConfirmedStep() {
      return this.step === 'confirmed';
    },

    // Step state getters for stepper (CSP-safe single identifiers)
    get isStep1Active() {
      return this.step === 'details';
    },
    get isStep1Done() {
      return this.step !== 'details';
    },
    get isStep2Active() {
      return this.step === 'otp';
    },
    get isStep2Done() {
      return this.step === 'payment' || this.step === 'confirmed';
    },
    get isStep2Pending() {
      return this.step === 'details';
    },
    get isStep3Active() {
      return this.step === 'payment';
    },
    get isStep3Done() {
      return this.step === 'confirmed';
    },
    get isStep3Pending() {
      return this.step === 'details' || this.step === 'otp';
    },
    get isStep4Active() {
      return this.step === 'confirmed';
    },
    get isStep4Pending() {
      return this.step !== 'confirmed';
    },

    // Stepper Circle class getters (100% CSP compliant)
    get step1CircleClass() {
      return this.isStep1Active ? 'step-circle-active' : 'step-circle-done';
    },
    get step2CircleClass() {
      if (this.isStep2Active) return 'step-circle-active';
      if (this.isStep2Done) return 'step-circle-done';
      return 'step-circle-pending';
    },
    get step3CircleClass() {
      if (this.isStep3Active) return 'step-circle-active';
      if (this.isStep3Done) return 'step-circle-done';
      return 'step-circle-pending';
    },
    get step4CircleClass() {
      return this.isStep4Active ? 'step-circle-active' : 'step-circle-pending';
    },

    // Stepper Text class getters (100% CSP compliant)
    get step1TextClass() {
      return this.isStep1Active ? 'step-text-active' : 'step-text-done';
    },
    get step2TextClass() {
      if (this.isStep2Active) return 'step-text-active';
      if (this.isStep2Done) return 'step-text-done';
      return 'step-text-pending';
    },
    get step3TextClass() {
      if (this.isStep3Active) return 'step-text-active';
      if (this.isStep3Done) return 'step-text-done';
      return 'step-text-pending';
    },
    get step4TextClass() {
      return this.isStep4Active ? 'step-text-active' : 'step-text-pending';
    },
    get hasErrorMessage() {
      return !!this.errorMessage;
    },
    get hasDebugOtp() {
      return !!this.debugOtp;
    },
    get isNotLoading() {
      return !this.loading;
    },
    get canResend() {
      return this.cooldown <= 0;
    },
    get isCooldownActive() {
      return this.cooldown > 0;
    },
    get cooldownText() {
      return `Resend in ${this.cooldown}s`;
    },
    get isResendDisabled() {
      return this.cooldown > 0 || this.loading;
    },
    get displayCheckin() {
      return formatDateDMY(this.checkin);
    },
    get displayCheckout() {
      return formatDateDMY(this.checkout);
    },
    get summaryDateText() {
      if (!this.checkin || !this.checkout) return '';
      return `${formatDateDMY(this.checkin)} to ${formatDateDMY(this.checkout)}`;
    },
    get summaryGuestText() {
      const nightsStr = `${this.nights} night${this.nights > 1 ? 's' : ''}`;
      const adultsStr = `${this.adults} adult${this.adults > 1 ? 's' : ''}`;
      const kidsStr = this.children > 0 ? `, ${this.children} child${this.children > 1 ? 'ren' : ''}` : '';
      return `${nightsStr} · ${adultsStr}${kidsStr}`;
    },
    get summaryTotalText() {
      return `₹${this.totalAmount}`;
    },
    get bookingReferenceText() {
      return this.bookingData ? this.bookingData.booking_reference : '';
    },
    get bookingRoomNameText() {
      return (this.bookingData && this.bookingData.room_type_name) ? this.bookingData.room_type_name : this.roomTypeName;
    },
    get bookingDatesText() {
      if (this.bookingData && this.bookingData.check_in) {
        return `${formatDateDMY(this.bookingData.check_in)} to ${formatDateDMY(this.bookingData.check_out)}`;
      }
      return this.summaryDateText;
    },
    get bookingTotalAmountText() {
      if (this.bookingData && this.bookingData.total_amount) {
        return `₹${this.bookingData.total_amount}`;
      }
      return `₹${this.totalAmount}`;
    },
    get hasReceiptDownloaded() {
      return !!this.receiptDownloaded;
    },
    get hasReceiptUrl() {
      return !!this.receiptUrl;
    },

    triggerReceiptDownload() {
      if (!this.receiptPdfUrl) return;
      try {
        const link = document.createElement('a');
        link.href = this.receiptPdfUrl;
        link.download = `Coral_Heights_Receipt_${this.bookingReferenceText || 'CH'}.pdf`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        this.receiptDownloaded = true;
      } catch (e) {
        console.warn('Auto PDF download failed, guest can use the manual link.', e);
      }
    },

    startCooldown(seconds) {
      this.cooldown = seconds;
      if (this.cooldownTimer) clearInterval(this.cooldownTimer);
      this.cooldownTimer = setInterval(() => {
        if (this.cooldown > 0) {
          this.cooldown--;
        } else {
          clearInterval(this.cooldownTimer);
          this.cooldownTimer = null;
        }
      }, 1000);
    },

    async sendOtp() {
      this.errorMessage = '';
      const cleanPhone = this.phone.replace(/[^0-9]/g, '');

      if (!this.guestName.trim()) {
        this.errorMessage = 'Please enter your full name.';
        return;
      }
      if (cleanPhone.length !== 10) {
        this.errorMessage = 'Phone number must be exactly 10 digits.';
        return;
      }
      if (this.email && this.email.trim()) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(this.email.trim())) {
          this.errorMessage = 'Please enter a valid email address, or leave it blank.';
          return;
        }
      }

      this.loading = true;
      const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

      try {
        const response = await fetch('/bookings/otp/send/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest'
          },
          body: JSON.stringify({ phone: cleanPhone })
        });
        const data = await response.json();

        if (response.ok && data.success) {
          this.step = 'otp';
          this.startCooldown(data.cooldown_seconds || 30);
          if (data.debug_otp) {
            this.debugOtp = data.debug_otp;
          }
        } else {
          this.errorMessage = data.error || 'Failed to send verification code. Please try again.';
        }
      } catch (err) {
        this.errorMessage = 'Network error. Please try again later.';
      } finally {
        this.loading = false;
      }
    },

    async resendOtp() {
      if (this.cooldown > 0 || this.loading) return;
      await this.sendOtp();
    },

    async verifyAndHold() {
      this.errorMessage = '';
      const cleanCode = this.code.trim();
      const cleanPhone = this.phone.replace(/[^0-9]/g, '');

      if (!cleanCode || cleanCode.length !== 6) {
        this.errorMessage = 'Please enter the 6-digit verification code.';
        return;
      }

      this.loading = true;
      const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

      try {
        const response = await fetch('/bookings/otp/verify-and-hold/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest'
          },
          body: JSON.stringify({
            phone: cleanPhone,
            code: cleanCode,
            guest_name: this.guestName.trim(),
            guest_email: (this.email && this.email.trim()) ? this.email.trim() : '',
            room_type: this.roomTypeSlug,
            check_in: this.checkin,
            check_out: this.checkout,
            adults: this.adults,
            children: this.children
          })
        });
        const data = await response.json();

        if (response.ok && data.success) {
          this.bookingData = data;
          this.paymentToken = data.payment_token || '';
          this.step = 'payment';
        } else {
          if (response.status === 409) {
            this.step = 'details';
            this.errorMessage = data.error || 'This room type just sold out for these dates. Please search again.';
          } else {
            this.errorMessage = data.error || 'Invalid verification code. Please try again.';
          }
        }
      } catch (err) {
        this.errorMessage = 'Network error. Please try again later.';
      } finally {
        this.loading = false;
      }
    },

    async mockPay() {
      this.errorMessage = '';
      if (!this.bookingData || !this.bookingData.booking_id) {
        this.errorMessage = 'Booking session expired. Please start again.';
        return;
      }

      this.loading = true;
      const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
      const token = this.paymentToken || (this.bookingData && this.bookingData.payment_token) || '';

      try {
        const response = await fetch(`/bookings/${this.bookingData.booking_id}/mock-pay/`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
            'X-Payment-Token': token
          },
          body: JSON.stringify({
            payment_token: token
          })
        });
        const data = await response.json();

        if (response.ok && data.success) {
          this.bookingData = { ...this.bookingData, ...data };
          this.receiptUrl = data.receipt_url || '';
          this.receiptPdfUrl = data.receipt_pdf_url || '';
          this.step = 'confirmed';
          this.$nextTick(() => this.triggerReceiptDownload());
        } else {
          this.errorMessage = data.error || 'Payment confirmation failed. Please try again.';
        }
      } catch (err) {
        this.errorMessage = 'Network error. Please try again later.';
      } finally {
        this.loading = false;
      }
    }
  }));

  // Catering & Event Enquiry Form component (CSP-safe)
  Alpine.data('enquiryForm', () => ({
    submitting: false,
    submitted: false,
    errors: {},

    onPhoneInput(e) {
      if (e && e.target) {
        e.target.setCustomValidity('');
        e.target.value = e.target.value.replace(/[^0-9]/g, '').slice(0, 10);
      }
    },

    init() {
      const urlParams = new URLSearchParams(window.location.search);
      if (urlParams.get('submitted') === 'true') {
        this.submitted = true;
        this.$nextTick(() => {
          const enquirySection = document.getElementById('enquiry');
          if (enquirySection) {
            enquirySection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
          }
        });
      }
    },

    get isNotSubmitting() {
      return !this.submitting;
    },

    get isSubmitting() {
      return this.submitting;
    },

    get isSubmitted() {
      return this.submitted;
    },

    get isNotSubmitted() {
      return !this.submitted;
    },

    get hasNonFieldError() {
      return !!(this.errors && this.errors.non_field_errors && this.errors.non_field_errors.length);
    },

    get nonFieldErrorMessage() {
      return this.hasNonFieldError ? this.errors.non_field_errors[0] : '';
    },

    get hasPhoneError() {
      return !!(this.errors && this.errors.contact_phone && this.errors.contact_phone.length);
    },

    get phoneErrorMessage() {
      return this.hasPhoneError ? this.errors.contact_phone[0] : '';
    },

    get phoneInputClass() {
      return this.hasPhoneError
        ? 'border-rose-500 bg-rose-50/20 focus:border-rose-500 focus:ring-rose-200'
        : 'border-gray-200 focus:border-gold focus:ring-gold/20';
    },

    get hasMenuRequirementsError() {
      return !!(this.errors && this.errors.menu_requirements && this.errors.menu_requirements.length);
    },

    get menuRequirementsErrorMessage() {
      return this.hasMenuRequirementsError ? this.errors.menu_requirements[0] : '';
    },

    get hasNotesError() {
      return !!(this.errors && this.errors.notes && this.errors.notes.length);
    },

    get notesErrorMessage() {
      return this.hasNotesError ? this.errors.notes[0] : '';
    },

    hasFieldError(fieldName) {
      return !!(this.errors && this.errors[fieldName] && this.errors[fieldName].length);
    },

    getFieldError(fieldName) {
      if (this.hasFieldError(fieldName)) {
        return this.errors[fieldName][0];
      }
      return '';
    },

    resetForm() {
      this.submitted = false;
      this.errors = {};
      // Remove ?submitted=true from URL cleanly without reloading
      if (window.history && window.history.replaceState) {
        const cleanUrl = window.location.pathname + window.location.hash;
        window.history.replaceState({}, document.title, cleanUrl);
      }
      this.$nextTick(() => {
        const form = document.getElementById('enquiry-form');
        if (form) form.reset();
      });
    },

    async submitForm(e) {
      if (e && typeof e.preventDefault === 'function') {
        e.preventDefault();
      }
      this.submitting = true;
      this.errors = {};

      const form = document.getElementById('enquiry-form') || (e ? e.target : null);
      if (!form) {
        this.submitting = false;
        return;
      }

      const formData = new FormData(form);

      // Client-side phone number validation (must be 10 digits)
      const phone = (formData.get('contact_phone') || '').toString().trim();
      if (!phone || !/^\d{10}$/.test(phone)) {
        this.errors = { contact_phone: ['Phone number must be exactly 10 digits.'] };
        this.submitting = false;
        this.$nextTick(() => {
          const el = document.getElementById('id_contact_phone');
          if (el) {
            el.setCustomValidity('Phone number must be exactly 10 digits.');
            el.focus();
            el.reportValidity();
          }
        });
        return;
      }

      const csrfToken = form.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

      try {
        const response = await fetch('/enquiries/submit/', {
          method: 'POST',
          body: formData,
          headers: {
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest'
          }
        });

        const data = await response.json();

        if (response.ok && data.success) {
          form.reset();
          this.submitted = true;
          const enquirySection = document.getElementById('enquiry');
          if (enquirySection) {
            enquirySection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
          }
        } else {
          this.errors = data.errors || { non_field_errors: ['Failed to submit enquiry. Please check fields and try again.'] };
          this.$nextTick(() => {
            if (this.hasFieldError('contact_phone')) {
              const el = document.getElementById('id_contact_phone');
              if (el) {
                const msg = this.getFieldError('contact_phone');
                el.setCustomValidity(msg);
                el.focus();
                el.reportValidity();
              }
            }
          });
        }
      } catch (err) {
        this.errors = { non_field_errors: ['Network error. Please try again later.'] };
      } finally {
        this.submitting = false;
      }
    }
  }));

  // Hotel Assistant Chatbot component (Taj-inspired clean luxury design)
  Alpine.data('chatbot', () => ({
    open: false,
    inputText: '',
    loading: false,
    topics: [],
    _launcherBtn: null,
    _inputEl: null,
    _messagesContainer: null,

    async init() {
      this._launcherBtn = document.getElementById('chatLauncherBtn');
      this._inputEl = document.getElementById('chatTextInput');
      this._messagesContainer = document.getElementById('chatMessagesList');

      await this.fetchTopics();
      this.renderInitialGreeting();
    },

    get isOpen() {
      return this.open;
    },
    get isClosed() {
      return !this.open;
    },
    get isLoading() {
      return this.loading;
    },
    get isNotLoading() {
      return !this.loading;
    },
    get canSend() {
      return this.inputText.trim().length > 0 && !this.loading;
    },
    get isSendDisabled() {
      return this.inputText.trim().length === 0 || this.loading;
    },

    toggleChat() {
      if (this.open) {
        this.closeChat();
      } else {
        this.openChat();
      }
    },

    openChat() {
      this.open = true;
      this.$nextTick(() => {
        if (this._inputEl) {
          this._inputEl.focus();
        }
        this.scrollToBottom();
      });
    },

    closeChat() {
      this.open = false;
      this.$nextTick(() => {
        if (this._launcherBtn) {
          this._launcherBtn.focus();
        }
      });
    },

    onInput(e) {
      this.inputText = (e && e.target ? e.target.value : '').slice(0, 300);
    },

    formatTime() {
      const d = new Date();
      let hours = d.getHours();
      const minutes = d.getMinutes();
      const ampm = hours >= 12 ? 'PM' : 'AM';
      hours = hours % 12;
      hours = hours ? hours : 12;
      const strMinutes = minutes < 10 ? '0' + minutes : minutes;
      return `${hours}:${strMinutes} ${ampm}`;
    },

    async fetchTopics() {
      try {
        const res = await fetch('/chat/topics/');
        if (res.ok) {
          const data = await res.json();
          this.topics = data.topics || [];
        }
      } catch (err) {
        this.topics = [
          { label: "Rooms & Rates", intent_id: "rooms_rates" },
          { label: "Check Availability", type: "scroll", value: "#availability" },
          { label: "Restaurant & Dining", intent_id: "restaurant" },
          { label: "Check-in & Policies", intent_id: "hotel_info" },
          { label: "Facilities & Amenities", intent_id: "facilities" },
          { label: "Location & Directions", intent_id: "directions" }
        ];
      }
    },

    renderInitialGreeting() {
      if (!this._messagesContainer) return;
      this._messagesContainer.textContent = '';

      // Centered Today badge
      const dateDiv = document.createElement('div');
      dateDiv.className = 'flex justify-center my-1.5';
      const dateBadge = document.createElement('span');
      dateBadge.className = 'text-[11px] font-medium text-stone-500 bg-stone-100 px-3 py-0.5 rounded-full shadow-2xs';
      dateBadge.textContent = 'Today';
      dateDiv.appendChild(dateBadge);
      this._messagesContainer.appendChild(dateDiv);

      // Assistant Message 1: Welcome
      this.addAssistantMessage("Welcome to Hotel Coral Heights! I am Cora, your 24/7 Hotel Assistant.");

      // Interactive Topic Action Pills
      const defaultActions = [
        { label: "Rooms & Rates", type: "topic", intent_id: "rooms_rates" },
        { label: "Check Availability", type: "scroll", value: "#availability" },
        { label: "Restaurant & Dining", type: "topic", intent_id: "restaurant" },
        { label: "Check-in & Policies", type: "topic", intent_id: "hotel_info" },
        { label: "Facilities & Amenities", type: "topic", intent_id: "facilities" },
        { label: "Location & Directions", type: "topic", intent_id: "directions" }
      ];

      const actions = (this.topics && this.topics.length > 0) ? this.topics.map(t => ({
        label: t.label,
        type: t.type || (t.intent_id ? 'topic' : 'topic'),
        intent_id: t.intent_id,
        value: t.value || t.intent_id || t.topic
      })) : defaultActions;

      this.addAssistantMessage("How may I help you today? Please choose a topic below or type your question:", actions);
    },

    resetChat() {
      this.inputText = '';
      if (this._inputEl) {
        this._inputEl.value = '';
      }
      this.renderInitialGreeting();
      this.$nextTick(() => {
        if (this._inputEl && window.innerWidth >= 640) {
          this._inputEl.focus();
        }
      });
    },

    scrollToBottom() {
      if (this._messagesContainer) {
        this._messagesContainer.scrollTop = this._messagesContainer.scrollHeight;
      }
    },

    addUserMessage(text) {
      if (!this._messagesContainer) return;

      const row = document.createElement('div');
      row.className = 'flex flex-col items-end mb-2.5 w-full';

      const bubble = document.createElement('div');
      bubble.className = 'bg-teal-900 text-white text-xs sm:text-[13px] rounded-2xl rounded-tr-xs px-3.5 py-2 shadow-2xs leading-relaxed break-words max-w-[85%] w-fit self-end';
      bubble.style.width = 'fit-content';
      bubble.style.maxWidth = '85%';
      bubble.style.marginLeft = 'auto';
      bubble.textContent = text;

      const meta = document.createElement('div');
      meta.className = 'text-[10px] text-slate-400 mt-0.5 pr-1 text-right';
      meta.textContent = this.formatTime();

      row.appendChild(bubble);
      row.appendChild(meta);
      this._messagesContainer.appendChild(row);
      this.scrollToBottom();
    },

    addAssistantMessage(text, actions) {
      if (!this._messagesContainer) return;

      const row = document.createElement('div');
      row.className = 'flex flex-col items-start mb-2.5 w-full';

      const bubble = document.createElement('div');
      bubble.className = 'bg-slate-100 text-slate-800 text-xs sm:text-[13px] rounded-2xl rounded-tl-xs px-3.5 py-2 shadow-2xs whitespace-pre-line leading-relaxed break-words max-w-[90%] w-fit self-start';
      bubble.style.width = 'fit-content';
      bubble.style.maxWidth = '90%';
      bubble.textContent = text;

      row.appendChild(bubble);

      if (actions && Array.isArray(actions) && actions.length > 0) {
        const actionsBox = document.createElement('div');
        actionsBox.className = 'flex flex-wrap gap-1.5 mt-2';

        actions.forEach(act => {
          if (!act || !act.type || !act.label) return;

          if (act.type === 'scroll') {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'px-3 py-1 bg-gold hover:bg-gold-light text-teal-950 font-semibold rounded-full text-xs transition-all shadow-2xs cursor-pointer border-0';
            btn.textContent = act.label;
            btn.setAttribute('aria-label', act.label);
            btn.addEventListener('click', () => {
              const target = document.querySelector(act.value);
              if (target) {
                target.scrollIntoView({ behavior: 'smooth' });
                if (window.innerWidth < 640) {
                  this.closeChat();
                }
              }
            });
            actionsBox.appendChild(btn);

          } else if (act.type === 'tel') {
            const a = document.createElement('a');
            a.href = `tel:${act.value}`;
            a.className = 'px-3 py-1 bg-teal-950 hover:bg-teal-900 text-gold font-medium rounded-full text-xs transition-all shadow-2xs inline-flex items-center gap-1';
            a.textContent = act.label;
            a.setAttribute('aria-label', act.label);
            actionsBox.appendChild(a);

          } else if (act.type === 'whatsapp') {
            const a = document.createElement('a');
            a.href = act.value;
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
            a.className = 'px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white font-medium rounded-full text-xs transition-all shadow-2xs inline-flex items-center gap-1';
            a.textContent = act.label;
            a.setAttribute('aria-label', act.label);
            actionsBox.appendChild(a);

          } else if (act.type === 'topic') {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'px-3 py-1 bg-white hover:bg-teal-50 text-teal-950 rounded-full text-xs font-medium border border-teal-900/15 hover:border-teal-700 transition-all shadow-2xs cursor-pointer';
            btn.textContent = act.label;
            btn.setAttribute('aria-label', act.label);
            btn.addEventListener('click', () => {
              const intentId = act.intent_id || act.value;
              if (intentId) {
                this.sendIntent(intentId, act.label);
              } else {
                this.sendDirectMessage(act.label);
              }
            });
            actionsBox.appendChild(btn);
          }
        });

        row.appendChild(actionsBox);
      }

      const meta = document.createElement('div');
      meta.className = 'text-[10px] text-slate-400 mt-0.5 pl-1';
      meta.textContent = this.formatTime();
      row.appendChild(meta);

      this._messagesContainer.appendChild(row);
      this.scrollToBottom();
    },

    showTypingIndicator() {
      if (!this._messagesContainer) return;
      let indicator = document.getElementById('chatTypingIndicator');
      if (indicator) return;

      indicator = document.createElement('div');
      indicator.id = 'chatTypingIndicator';
      indicator.className = 'flex items-center gap-1.5 p-2 bg-slate-100 rounded-full w-14 mb-2 shadow-2xs';
      indicator.setAttribute('aria-label', 'Hotel assistant is typing');

      for (let i = 0; i < 3; i++) {
        const dot = document.createElement('span');
        dot.className = 'w-1.5 h-1.5 bg-teal-700 rounded-full animate-bounce';
        dot.style.animationDelay = `${i * 150}ms`;
        indicator.appendChild(dot);
      }

      this._messagesContainer.appendChild(indicator);
      this.scrollToBottom();
    },

    hideTypingIndicator() {
      const indicator = document.getElementById('chatTypingIndicator');
      if (indicator && indicator.parentElement) {
        indicator.parentElement.removeChild(indicator);
      }
    },

    sendIntent(intentId, label) {
      if (!intentId || this.loading) return;
      this.addUserMessage(label || intentId);
      this.loading = true;
      this.showTypingIndicator();

      const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

      fetch('/chat/ask/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
          'X-Requested-With': 'XMLHttpRequest'
        },
        body: JSON.stringify({ intent_id: intentId })
      })
      .then(res => res.json().then(data => ({ ok: res.ok, status: res.status, data })))
      .then(({ ok, status, data }) => {
        this.hideTypingIndicator();
        if (ok) {
          this.addAssistantMessage(data.answer, data.actions);
        } else {
          this.addAssistantMessage(
            data.error || "I'm having trouble processing that request right now.",
            [{ label: "Call Front Desk", type: "tel", value: "+919496200777" }]
          );
        }
      })
      .catch(() => {
        this.hideTypingIndicator();
        this.addAssistantMessage(
          "We're having trouble connecting to the hotel server right now.",
          [{ label: "Call Front Desk", type: "tel", value: "+919496200777" }]
        );
      })
      .finally(() => {
        this.loading = false;
        this.scrollToBottom();
      });
    },

    sendDirectMessage(msgText) {
      this.inputText = msgText;
      this.sendMessage();
    },

    async sendMessage() {
      const text = this.inputText.trim();
      if (!text || this.loading) return;

      this.inputText = '';
      if (this._inputEl) {
        this._inputEl.value = '';
      }

      this.addUserMessage(text);
      this.loading = true;
      this.showTypingIndicator();

      const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

      try {
        const res = await fetch('/chat/ask/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest'
          },
          body: JSON.stringify({ message: text })
        });

        const data = await res.json();
        this.hideTypingIndicator();

        if (res.ok) {
          this.addAssistantMessage(data.answer, data.actions);
        } else if (res.status === 429) {
          this.addAssistantMessage(
            data.error || "You've sent several messages. Please wait a moment before sending another message, or reach us on WhatsApp.",
            [
              { label: "Chat on WhatsApp", type: "whatsapp", value: "https://wa.me/919496200777" }
            ]
          );
        } else {
          this.addAssistantMessage(
            data.error || "I'm having trouble processing that request right now. Please call our front desk directly at +91 9496200777.",
            [
              { label: "Call Front Desk", type: "tel", value: "+919496200777" }
            ]
          );
        }
      } catch (err) {
        this.hideTypingIndicator();
        this.addAssistantMessage(
          "We're having trouble connecting to the hotel server right now. Please call our front desk directly at +91 9496200777 or message us on WhatsApp.",
          [
            { label: "Call Front Desk", type: "tel", value: "+919496200777" }
          ]
        );
      } finally {
        this.loading = false;
        this.$nextTick(() => {
          if (this._inputEl && window.innerWidth >= 640) {
            this._inputEl.focus();
          }
        });
      }
    }
  }));

  // Horizontal Attractions Timeline with seamless infinite scrolling
  Alpine.data('attractionsTimeline', () => ({
    _setWidth: 0,
    _stepWidth: 280,
    _isAdjusting: false,

    init() {
      const track = this.$refs.track;
      if (!track) return;

      const originals = Array.from(track.querySelectorAll('.timeline-h-item'));
      if (!originals.length) return;

      this.$nextTick(() => {
        const firstItem = originals[0];
        this._stepWidth = firstItem.offsetWidth || 280;
        this._setWidth = originals.reduce((sum, el) => sum + el.offsetWidth, 0);
        if (!this._setWidth) return;

        // Clone sets before and after so scrolling is seamless in both directions
        const beforeFrag = document.createDocumentFragment();
        const afterFrag = document.createDocumentFragment();
        const prepareClone = (item) => {
          const clone = item.cloneNode(true);
          clone.classList.add('visible');
          clone.setAttribute('aria-hidden', 'true');
          clone.querySelectorAll('a, button, input, select, textarea, [tabindex]').forEach((el) => {
            el.setAttribute('tabindex', '-1');
          });
          return clone;
        };

        originals.forEach((item) => {
          beforeFrag.appendChild(prepareClone(item));
          afterFrag.appendChild(prepareClone(item));
        });

        track.insertBefore(beforeFrag, track.firstChild);
        track.appendChild(afterFrag);

        // Start positioned at the first original item (middle set)
        this._isAdjusting = true;
        track.scrollLeft = this._setWidth;
        this._isAdjusting = false;

        track.addEventListener('scroll', () => {
          if (this._isAdjusting || !this._setWidth) return;
          if (track.scrollLeft >= this._setWidth * 2) {
            this._isAdjusting = true;
            track.scrollLeft -= this._setWidth;
            this._isAdjusting = false;
          } else if (track.scrollLeft <= 0) {
            this._isAdjusting = true;
            track.scrollLeft += this._setWidth;
            this._isAdjusting = false;
          }
        }, { passive: true });
      });
    },

    scrollNext() {
      const track = this.$refs.track;
      if (!track || !this._setWidth) return;

      if (track.scrollLeft + this._stepWidth >= this._setWidth * 2) {
        this._isAdjusting = true;
        track.scrollLeft -= this._setWidth;
        this._isAdjusting = false;
      }
      track.scrollBy({ left: this._stepWidth, behavior: 'smooth' });
    },

    scrollPrev() {
      const track = this.$refs.track;
      if (!track || !this._setWidth) return;

      if (track.scrollLeft - this._stepWidth <= 0) {
        this._isAdjusting = true;
        track.scrollLeft += this._setWidth;
        this._isAdjusting = false;
      }
      track.scrollBy({ left: -this._stepWidth, behavior: 'smooth' });
    }
  }));

  // CSP-safe Gallery Lightbox for Home & Full Gallery page
  Alpine.data('galleryLightbox', () => ({
    isOpen: false,
    activeIndex: 0,
    items: [],

    init() {
      this._collectItems();
    },

    _collectItems() {
      const els = this.$el.querySelectorAll('.gallery-lightbox-item');
      this.items = Array.from(els).map((el) => ({
        src: el.dataset.gallerySrc || '',
        type: el.dataset.galleryType || 'image',
        title: el.dataset.galleryTitle || ''
      }));
    },

    _pauseVideo() {
      const video = this.$refs.lightboxVideo;
      if (video && typeof video.pause === 'function') {
        video.pause();
      }
    },

    openAt(event) {
      if (!this.items.length) this._collectItems();
      const btn = event.currentTarget;
      const idx = parseInt(btn.dataset.galleryIndex || '0', 10);
      this.activeIndex = isNaN(idx) ? 0 : idx;
      this.isOpen = true;
      document.body.classList.add('overflow-hidden');
    },

    close() {
      this._pauseVideo();
      this.isOpen = false;
      document.body.classList.remove('overflow-hidden');
    },

    next() {
      if (!this.isOpen || this.items.length < 2) return;
      this._pauseVideo();
      this.activeIndex = (this.activeIndex + 1) % this.items.length;
    },

    prev() {
      if (!this.isOpen || this.items.length < 2) return;
      this._pauseVideo();
      this.activeIndex = (this.activeIndex - 1 + this.items.length) % this.items.length;
    },

    noop() {},

    get hasMultiple() {
      return this.items.length > 1;
    },

    get isVideo() {
      return Boolean(this.items[this.activeIndex] && this.items[this.activeIndex].type === 'video');
    },

    get isImage() {
      return !this.isVideo;
    },

    get currentImageSrc() {
      return this.isVideo ? '' : this.currentSrc;
    },

    get currentVideoSrc() {
      return this.isVideo ? this.currentSrc : '';
    },

    get currentSrc() {
      return this.items[this.activeIndex] ? this.items[this.activeIndex].src : '';
    },

    get currentTitle() {
      return this.items[this.activeIndex] ? this.items[this.activeIndex].title : '';
    },

    get currentAlt() {
      return this.currentTitle || 'Hotel Coral Heights Gallery';
    },

    get hasCaption() {
      return Boolean(this.currentTitle);
    },

    get counterText() {
      if (!this.items.length) return '0 / 0';
      return `${this.activeIndex + 1} / ${this.items.length}`;
    }
  }));

  // Single-image modal viewer (e.g. Nearby Attractions, CSP-safe)
  Alpine.data('imageModal', () => ({
    isOpen: false,
    src: '',
    title: '',
    subtitle: '',
    description: '',

    init() {
      window.addEventListener('open-image-modal', (event) => {
        this.open(event.detail);
      });
    },

    open(detail) {
      if (!detail || !detail.src) return;
      this.src = detail.src;
      this.title = detail.title || '';
      this.subtitle = detail.subtitle || '';
      this.description = detail.description || '';
      this.isOpen = true;
      document.body.classList.add('overflow-hidden');
    },

    close() {
      this.isOpen = false;
      document.body.classList.remove('overflow-hidden');
    },

    get imageAlt() {
      return this.title || 'Attraction image';
    },

    get hasDetails() {
      return Boolean(this.title || this.subtitle || this.description);
    }
  }));

});

/* ── Scroll-reveal & Parallax (runs after DOM ready) ─────── */

document.addEventListener('DOMContentLoaded', () => {
  // 1. IntersectionObserver for scroll-reveal animations
  const observerOptions = { threshold: 0.12, rootMargin: '0px 0px -40px 0px' };

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  }, observerOptions);

  document.querySelectorAll('.reveal').forEach(el => observer.observe(el));

  // Staggered children reveal — observe every .reveal-child individually so scrolling up from bottom reveals items immediately
  const childObserver = new IntersectionObserver((entries) => {
    let batchIdx = 0;
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const delay = Math.min(batchIdx * 90, 360);
        batchIdx += 1;
        setTimeout(() => entry.target.classList.add('visible'), delay);
        childObserver.unobserve(entry.target);
      }
    });
  }, { threshold: 0.05, rootMargin: '0px 0px -20px 0px' });

  document.querySelectorAll('.reveal-child').forEach(el => {
    childObserver.observe(el);
  });

  // 2. Scroll-driven vertical & horizontal parallax with smooth inertia (keeps gliding briefly after scroll stops)
  const parallaxImgs = Array.from(document.querySelectorAll('#facilities .facilities-parallax-img[data-parallax-axis]'));
  const prefersReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (parallaxImgs.length > 0 && !prefersReducedMotion) {
    const SCALE = 1.42; // 21% bleed on each side
    const LERP = 0.075; // Smooth inertia tail after scrolling stops
    const items = parallaxImgs.map((img) => ({
      img,
      frame: img.closest('.facilities-parallax-frame'),
      axis: img.dataset.parallaxAxis === 'x' ? 'x' : 'y',
      direction: (parseFloat(img.dataset.parallaxDir) || 1) >= 0 ? 1 : -1,
      current: 0,
      target: 0,
    })).filter((item) => item.frame);

    let rafId = null;

    const computeTargets = () => {
      const vh = window.innerHeight || document.documentElement.clientHeight;
      items.forEach((item) => {
        const rect = item.frame.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) return;

        const rawProgress = (vh * 0.5 - (rect.top + rect.height * 0.5)) / (vh * 0.65 + rect.height);
        const progress = Math.max(-0.55, Math.min(0.55, rawProgress));
        const maxTravel = (item.axis === 'x' ? rect.width : rect.height) * 0.34;
        item.target = progress * maxTravel * item.direction;
      });
    };

    const animate = () => {
      let moving = false;
      items.forEach((item) => {
        const diff = item.target - item.current;
        if (Math.abs(diff) > 0.05) {
          item.current += diff * LERP;
          moving = true;
        } else {
          item.current = item.target;
        }

        if (item.axis === 'x') {
          item.img.style.transform = `translate3d(${item.current.toFixed(2)}px, 0, 0) scale(${SCALE})`;
        } else {
          item.img.style.transform = `translate3d(0, ${item.current.toFixed(2)}px, 0) scale(${SCALE})`;
        }
      });

      if (moving) {
        rafId = window.requestAnimationFrame(animate);
      } else {
        rafId = null;
      }
    };

    const onScrollOrResize = () => {
      computeTargets();
      if (!rafId) {
        rafId = window.requestAnimationFrame(animate);
      }
    };

    window.addEventListener('scroll', onScrollOrResize, { passive: true });
    window.addEventListener('resize', onScrollOrResize, { passive: true });

    // Snap immediately on initial load, then smooth-lerp on subsequent scrolls
    computeTargets();
    items.forEach((item) => {
      item.current = item.target;
    });
    animate();
  }

  // 2b. CSP-safe fallback image handler for facilities parallax images
  document.querySelectorAll('.facilities-parallax-img[data-fallback-src]').forEach((img) => {
    img.addEventListener('error', () => {
      const fallback = img.dataset.fallbackSrc;
      if (fallback && img.getAttribute('src') !== fallback) {
        img.src = fallback;
      }
    }, { once: true });
  });

  // 3. Delegated click handler for Nearby Attractions image modal (works on cloned infinite-loop items too)
  const attractionsSection = document.getElementById('attractions');
  if (attractionsSection) {
    attractionsSection.addEventListener('click', (event) => {
      const trigger = event.target.closest('[data-attraction-modal-trigger]');
      if (!trigger) return;
      const src = trigger.dataset.modalSrc;
      if (!src) return;
      window.dispatchEvent(new CustomEvent('open-image-modal', {
        detail: {
          src,
          title: trigger.dataset.modalTitle || '',
          subtitle: trigger.dataset.modalSubtitle || '',
          description: trigger.dataset.modalDescription || ''
        }
      }));
    });
  }
});
