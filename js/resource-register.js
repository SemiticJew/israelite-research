// Free study-resource registration (Semitic Jew Institute).
// Conversion rule: count ONLY a new, server-confirmed registration.
// The server answers {ok:true, created:true, id} for a new email+resource and
// {ok:true, created:false} for a repeat. The random id is sent as the Google Ads
// transaction_id, so even a replayed response cannot be counted twice.
(() => {
  const section = document.getElementById('register');
  if (!section) return;
  const ADS_SEND_TO = 'AW-18308821309/xVhjCOPcqMcdEL3iqZpE';
  let endpoint;
  try { endpoint = new URL(section.dataset.registerApi); if (endpoint.protocol !== 'https:' && endpoint.hostname !== 'localhost') return; } catch { return; }
  const form = section.querySelector('form');
  const button = form.querySelector('button[type=submit]');
  const status = form.querySelector('.reg-status');
  const success = section.querySelector('.reg-success');
  let widget, token = '', sending = false;

  const countConversion = (id) => {
    if (typeof window.gtag !== 'function' || typeof id !== 'string' || !/^[a-f0-9-]{36}$/.test(id)) return;
    window.gtag('event', 'conversion', { send_to: ADS_SEND_TO, transaction_id: id });
    window.gtag('event', 'sign_up', { method: 'study_resource' });
  };

  window.resourceRegisterReady = () => {
    widget = window.turnstile.render('#reg-challenge', {
      sitekey: section.dataset.turnstileSitekey, action: 'resource-register', theme: 'auto',
      callback: (value) => { token = value; button.disabled = sending; },
      'expired-callback': () => { token = ''; button.disabled = true; },
      'error-callback': () => { token = ''; button.disabled = true; status.textContent = 'The spam check could not load. Please refresh and try again.'; }
    });
  };
  const script = document.createElement('script');
  script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?onload=resourceRegisterReady&render=explicit';
  script.async = true;
  document.head.append(script);

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (sending) return;
    const data = new FormData(form);
    const email = String(data.get('email') || '').trim();
    if (!form.elements.email.checkValidity() || !email) { status.textContent = 'Please enter a valid email address.'; return; }
    if (!data.has('consent')) { status.textContent = 'Please agree to the registration terms.'; return; }
    if (!token) { status.textContent = 'Please complete the spam check.'; return; }
    sending = true; button.disabled = true; status.textContent = 'Registering…';
    try {
      const response = await fetch(new URL('/register', endpoint), {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, cache: 'no-store', credentials: 'omit',
        signal: AbortSignal.timeout(20000),
        body: JSON.stringify({ email, resource: section.dataset.resource, consent: true, updates: data.has('updates'), token })
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok || body.ok !== true) throw Object.assign(new Error('Unconfirmed'), { status: response.status });
      if (body.created === true) countConversion(body.id);
      status.textContent = body.created === true ? '' : 'This email is already registered. Your Study Edition is below.';
      form.hidden = true;
      success.hidden = false;
    } catch (error) {
      status.textContent = error.status === 400 ? 'Please check your email and complete the spam check again.'
        : 'We couldn’t confirm your registration. Please try again; registering twice will not count twice.';
    } finally {
      sending = false; token = '';
      if (widget !== undefined && window.turnstile) window.turnstile.reset(widget);
      button.disabled = true;
    }
  });
})();
