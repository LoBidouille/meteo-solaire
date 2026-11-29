(() => {
  const TYPE = 'meteo-solaire-card';
  if (customElements.get(TYPE)) return;

  const DEFAULTS = {
    title: 'Météo solaire',
    weather_entity: 'weather.meteo_solaire',
    forecast_entity: 'sensor.meteo_solaire_semaine',
    rain_entity: 'sensor.meteo_solaire_prochaines_precipitations',
    updated_entity: 'sensor.meteo_solaire_mise_a_jour',
    theme: 'dark',
  };
  const WEATHER = {
    sunny: ['Ensoleillé', 'weather-sunny'],
    'clear-night': ['Nuit dégagée', 'weather-night'],
    partlycloudy: ['Éclaircies', 'weather-partly-cloudy'],
    cloudy: ['Couvert', 'weather-cloudy'],
    fog: ['Brouillard', 'weather-fog'],
    rainy: ['Pluie', 'weather-rainy'],
    pouring: ['Forte pluie', 'weather-pouring'],
    lightning: ['Orages', 'weather-lightning'],
    'lightning-rainy': ['Orages et pluie', 'weather-lightning-rainy'],
    snowy: ['Neige', 'weather-snowy'],
    'snowy-rainy': ['Pluie et neige', 'weather-snowy-rainy'],
    hail: ['Grêle', 'weather-hail'],
    windy: ['Venteux', 'weather-windy'],
    'windy-variant': ['Venteux', 'weather-windy-variant'],
    exceptional: ['Météo inhabituelle', 'alert-circle-outline'],
  };

  const styles = `
    :host { display:block; container-type:inline-size; }
    * { box-sizing:border-box; }
    ha-card { display:block; max-width:960px; margin-inline:auto; overflow:hidden; border-radius:var(--ha-card-border-radius, 16px);
      --paper:#111c2b; --edge:#2a384a; --ink:#f2f5f9; --muted:#a9b8c9;
      --solar:#ffca72; --bar:#a97a3e; --sky:#a7d4fb; --wash:#1a293a; --selected:#222e3c;
      background:var(--paper); border:1px solid var(--edge); color:var(--ink); box-shadow:none;
      font:400 14px/1.45 var(--primary-font-family, system-ui, sans-serif); }
    ha-card.light { --paper:#fbfcfe; --edge:#d7dfe7; --ink:#152435; --muted:#4d6174;
      --solar:#7f4d0d; --bar:#d49a4e; --sky:#215a84; --wash:#eef4f9; --selected:#f4ebdc; }
    h2,h3,p,dl,dd { margin:0; }
    ha-icon { display:inline-flex; flex:none; --mdc-icon-size:18px; }
    .head,.board,.weather-week,.detail,.foot { padding-inline:28px; }
    .head { display:flex; align-items:center; justify-content:space-between; gap:16px;
      padding-block:20px; border-bottom:1px solid var(--edge); }
    .brand,.current,.condition,.alert { display:flex; align-items:center; gap:11px; }
    .brand-mark { display:block; flex:none; width:48px; height:48px; object-fit:contain; }
    h2 { font-size:22px; line-height:1.15; font-weight:680; letter-spacing:-.025em; overflow-wrap:anywhere; }
    h3 { font-size:17px; line-height:1.25; font-weight:670; letter-spacing:-.015em; }
    .place,.condition-label,.small,dt,.axis,.day-label,.foot { font-size:12px; color:var(--muted); }
    .place { margin-top:4px; }
    .current { gap:9px; min-width:0; flex:none; }
    .current ha-icon { color:var(--sky); --mdc-icon-size:28px; }
    .temperature { font-size:25px; font-weight:650; letter-spacing:-.03em; white-space:nowrap; }
    .condition { flex-direction:column; align-items:flex-start; gap:0; }
    .board { display:grid; grid-template-columns:minmax(150px,.7fr) minmax(0,1.8fr);
      column-gap:24px; padding-block:24px 22px; }
    .hero { padding:8px 16px 8px 0; align-self:center; }
    .hero-value { margin-top:4px; color:var(--solar); font-size:52px; line-height:1.05;
      font-weight:680; letter-spacing:-.04em; font-variant-numeric:tabular-nums; }
    .hero-value small { font-size:17px; letter-spacing:0; font-weight:550; white-space:nowrap; }
    .hero-next { margin-top:12px; color:var(--muted); font-size:13px; }
    .hero-next strong,.total strong { color:var(--ink); font-weight:650; }
    .chart-head,.detail-head { display:flex; justify-content:space-between; align-items:baseline; gap:8px; }
    .total { text-align:right; flex:none; }
    .total strong { font-size:16px; }
    .plot { position:relative; margin-top:9px; padding-left:29px; --plot-height:102px; }
    .plot-lines { position:absolute; inset:26px 0 auto 29px; height:var(--plot-height);
      display:flex; flex-direction:column; justify-content:space-between; pointer-events:none; }
    .plot-lines i { position:relative; display:block; border-top:1px dashed var(--edge); }
    .axis { position:absolute; right:calc(100% + 5px); top:0; transform:translateY(-50%); font-style:normal; }
    .days { display:grid; grid-template-columns:repeat(var(--count,7),minmax(0,1fr)); gap:2px; }
    .day { display:grid; grid-template-rows:26px var(--plot-height) 24px; justify-items:center;
      padding:0 2px; min-width:0; position:relative; appearance:none; cursor:pointer;
      color:var(--ink); background:none; border:0; border-radius:8px; font:inherit; }
    .day[aria-pressed=true] { background:var(--selected); }
    .day:hover,.weather-day:hover { background:var(--wash); }
    .day:focus-visible,.weather-day:focus-visible { outline:2px solid var(--sky); outline-offset:1px; z-index:1; }
    .day-energy { align-self:center; font-size:12px; font-weight:650; font-variant-numeric:tabular-nums; }
    .day-label { align-self:center; text-transform:capitalize; white-space:nowrap; }
    .bar { width: clamp(12px,54%,31px); align-self:end; height:var(--height,0%); min-height:0;
      border-radius:4px 4px 0 0; background:var(--bar); }
    .day[aria-pressed=true] .bar { background:var(--solar); }
    .day[aria-pressed=true] .day-energy,.day[aria-pressed=true] .day-label { color:var(--solar); }
    .weather-week { padding-block:17px 20px; }
    .board + .weather-week { border-top:1px solid var(--edge); }
    .weather-days { display:grid; grid-template-columns:repeat(var(--count,7),minmax(0,1fr)); gap:4px; margin-top:10px; }
    .weather-day { display:grid; justify-items:center; gap:4px; min-width:0; min-height:96px;
      padding:8px 3px; appearance:none; border:1px solid transparent; border-radius:8px;
      background:none; color:var(--ink); font:inherit; cursor:pointer; }
    .weather-day[aria-pressed=true] { background:var(--wash); border-color:color-mix(in srgb,var(--sky) 38%,var(--edge)); }
    .weather-day[aria-pressed=true] .day-label { color:var(--sky); font-weight:650; }
    .weather-day ha-icon { color:var(--sky); --mdc-icon-size:24px; }
    .weather-day ha-icon[icon="mdi:weather-sunny"],.weather-day ha-icon[icon="mdi:weather-partly-cloudy"] { color:var(--solar); }
    .weather-temperatures { display:flex; align-items:baseline; gap:5px; white-space:nowrap;
      font-variant-numeric:tabular-nums; font-weight:650; }
    .weather-low { color:var(--muted); font-weight:400; }
    .weather-rain { color:var(--muted); font-size:12px; white-space:nowrap; }
    .weather-rain.wet { color:var(--sky); }
    .weather-wind { display:flex; justify-content:center; gap:4px; width:100%; margin-top:2px;
      padding-top:5px; border-top:1px solid var(--edge); color:var(--muted); font-size:12px;
      font-variant-numeric:tabular-nums; white-space:nowrap; }
    .weather-wind strong { color:var(--ink); font-weight:650; }
    .weather-wind-key { display:flex; align-items:center; gap:6px; margin-top:9px; }
    .weather-wind-key ha-icon { color:var(--sky); --mdc-icon-size:15px; }
    .detail { border-top:1px solid var(--edge); padding-block:15px 17px; }
    .detail-head h3::first-letter { text-transform:uppercase; }
    .metrics { display:grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap:12px; margin-top:12px; }
    .metric { min-width:0; border-left:1px solid var(--edge); padding-left:12px; }
    .metric:first-child { border-left:0; padding-left:0; }
    dt { display:flex; align-items:center; gap:6px; }
    dt ha-icon { --mdc-icon-size:15px; color:var(--sky); }
    dd { margin-top:3px; font-weight:640; font-size:16px; }
    dd .small { font-weight:400; display:block; }
    .foot { display:flex; justify-content:space-between; flex-wrap:wrap; align-items:center; gap:7px 16px;
      padding-block:12px; border-top:1px solid var(--edge); background:var(--wash); }
    .alert { color:var(--ink); gap:7px; }
    .alert ha-icon { color:var(--sky); --mdc-icon-size:16px; }
    .placeholder { padding:32px 28px 36px; color:var(--muted); }
    .placeholder strong { display:block; color:var(--ink); margin-bottom:5px; }
    @container (max-width:610px) {
      .head,.board,.weather-week,.detail,.foot { padding-inline:16px; }
      .head { padding-block:15px; }
      .board { grid-template-columns:minmax(0,1fr); gap:18px; padding-block:16px; }
      .hero { padding:0; display:grid; grid-template-columns:1fr auto; align-items:center; gap:3px 12px; }
      .hero-value { font-size:43px; grid-column:1; }
      .hero-next { grid-column:2; grid-row:2; margin-top:0; text-align:right; }
      .metrics { grid-template-columns:repeat(2,minmax(0,1fr)); row-gap:12px; }
      .metric:nth-child(odd) { border-left:0; padding-left:0; }
    }
    @container (max-width:460px) {
      .weather-days { grid-template-columns:repeat(4,minmax(0,1fr)); gap:4px 2px; }
      .weather-rain { font-size:11px; }
    }
    @container (max-width:360px) {
      .head,.board,.weather-week,.detail,.foot { padding-inline:12px; }
      .head { gap:8px; }
      .brand,.current { gap:7px; }
      .brand-mark { width:36px; height:36px; }
      h2 { font-size:19px; }
      .temperature { font-size:20px; }
      .current ha-icon { --mdc-icon-size:24px; }
      .condition-label { display:none; }
      .plot { padding-left:20px; }
      .plot-lines { left:20px; }
      .day-label,.day-energy,.axis { font-size:11px; }
    }
  `;

  const number = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 });
  const longDay = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' });
  const weekdays = ['dim', 'lun', 'mar', 'mer', 'jeu', 'ven', 'sam'];
  const escapes = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const escape = value => String(value ?? '').replace(/[&<>"']/g, key => escapes[key]);
  function numeric(value) {
    if (typeof value !== 'number' && !(typeof value === 'string' && value.trim())) return null;
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  const format = value => numeric(value) === null ? '—' : number.format(value);
  const measure = (value, unit) => numeric(value) === null ? '—' : `${format(value)} ${unit}`;
  const degrees = value => numeric(value) === null ? '—' : `${format(value)}°`;
  const icon = name => `<ha-icon icon="mdi:${name}" aria-hidden="true"></ha-icon>`;
  const conditionFor = key => Object.hasOwn(WEATHER, key) ? WEATHER[key] : ['Météo indisponible', 'help-circle-outline'];
  const dayLabel = (date, index) => index === 0 ? 'Auj.' : weekdays[date.getUTCDay()];
  const validDay = value => typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) && Number.isFinite(Date.parse(value));
  const availableState = state => state?.state !== 'unavailable' ? state : undefined;

  function metric(label, name, value, extra = '') {
    return `<div class="metric"><dt>${icon(name)}${label}</dt><dd>${value}${extra ? `<span class="small">${extra}</span>` : ''}</dd></div>`;
  }

  class MeteoSolaireCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: 'open' });
      this.shadowRoot.innerHTML = `<style>${styles}</style><ha-card><div class="content"></div></ha-card>`;
      this.card = this.shadowRoot.querySelector('ha-card');
      this.content = this.shadowRoot.querySelector('.content');
      this.content.addEventListener('click', event => {
        const button = event.target.closest('button[data-date]');
        if (button) this.selectDay(button.dataset.date);
      });
    }

    static getStubConfig() {
      return { ...DEFAULTS };
    }

    setConfig(config) {
      this.config = { ...DEFAULTS, ...config };
      if (!['auto', 'dark', 'light'].includes(this.config.theme)) throw new Error('Choisis auto, dark ou light pour theme.');
      this.last = undefined;
      this.render();
    }

    set hass(hass) {
      this.system = hass;
      this.render();
    }

    getCardSize() { return 12; }
    getGridOptions() { return { columns: 'full', min_columns: 6, rows: 'auto' }; }

    time(value, weekday = false) {
      const stamp = Date.parse(value);
      if (!Number.isFinite(stamp)) return '';
      const options = { hour: '2-digit', minute: '2-digit' };
      if (weekday) options.weekday = 'short';
      if (this.system.config?.time_zone) options.timeZone = this.system.config.time_zone;
      return new Intl.DateTimeFormat('fr-FR', options).format(stamp);
    }

    rainStatus(rain, radar) {
      const radarTime = this.time(radar?.state, true);
      if (radarTime && Date.parse(radar.state) >= Date.now() - 900_000) return `Pluie vers ${radarTime} · radar Météo-France`;
      const forecastTime = this.time(rain?.state, true);
      if (forecastTime) return `Précipitations vers ${forecastTime}`;
      if (rain?.attributes?.prevision_disponible) return 'Pas de précipitations prévues dans les 6 h';
      return 'Prévision de précipitations indisponible';
    }

    chart(days) {
      const highest = Math.max(0, ...days.map(day => numeric(day.production_kwh) ?? 0));
      const ceiling = Math.max(2, Math.ceil(highest / 2) * 2);
      const bars = days.map((day, index) => {
        const date = new Date(day.date);
        const energy = numeric(day.production_kwh);
        const label = dayLabel(date, index);
        const spoken = `${longDay.format(date)}, ${energy === null ? 'production indisponible' : measure(energy, 'kWh')}`;
        return `<button class="day" type="button" data-series="solar" data-date="${day.date}" aria-controls="forecast-detail" aria-pressed="false" aria-label="${spoken}">
          <span class="day-energy" aria-hidden="true">${format(energy)}</span>
          <span class="bar" aria-hidden="true" style="--height:${100 * Math.max(0, energy ?? 0) / ceiling}%"></span>
          <span class="day-label" aria-hidden="true">${label}</span></button>`;
      }).join('');
      const guides = highest > 0 ? `<div class="plot-lines" aria-hidden="true">${[ceiling, ceiling / 2, 0].map(tick => `<i><span class="axis">${format(tick)}</span></i>`).join('')}</div>` : '';
      return `<div class="plot">${guides}<div class="days" style="--count:${days.length}" role="group" aria-label="Production par jour en kilowattheures">${bars}</div></div>`;
    }

    weatherWeek(days) {
      const buttons = days.map((day, index) => {
        const date = new Date(day.date);
        const [condition, weatherIcon] = conditionFor(day.condition);
        const minimum = degrees(day.temperature_min_c);
        const maximum = degrees(day.temperature_max_c);
        const rain = measure(day.precipitations_mm, 'mm');
        const [wind, gusts] = [day.vent_max_kmh, day.rafales_max_kmh].map(value => {
          const speed = numeric(value);
          return speed === null ? null : Math.round(speed);
        });
        const spoken = `${longDay.format(date)}, ${condition}, maximum ${maximum}, minimum ${minimum}, précipitations ${rain}, vent max. ${measure(wind, 'km/h')}, rafales ${measure(gusts, 'km/h')}`;
        return `<button class="weather-day" type="button" data-series="weather" data-date="${day.date}" aria-controls="forecast-detail" aria-pressed="false" aria-label="${escape(spoken)}">
          <span class="day-label" aria-hidden="true">${dayLabel(date, index)}</span>
          ${icon(weatherIcon)}
          <span class="weather-temperatures" aria-hidden="true">${maximum}<span class="weather-low">${minimum}</span></span>
          <span class="weather-rain${numeric(day.precipitations_mm) > 0 ? ' wet' : ''}" aria-hidden="true">${rain}</span>
          <span class="weather-wind" aria-hidden="true">${format(wind)} / <strong>${format(gusts)}</strong></span>
        </button>`;
      }).join('');
      return `<section class="weather-week" aria-label="Météo sur 7 jours">
        <div class="chart-head"><h3>Météo sur 7 jours</h3><span class="small">Temp. max. / min.</span></div>
        <div class="weather-days" style="--count:${days.length}">${buttons}</div>
        <p class="weather-wind-key small">${icon('weather-windy')}Vent max. / rafales (km/h)</p>
      </section>`;
    }

    selectDay(date) {
      const day = this.days.find(item => item.date === date);
      const detail = this.content.querySelector('#forecast-detail');
      if (!day || !detail) return;
      this.selected = date;
      for (const button of this.content.querySelectorAll('button[data-date]')) {
        button.setAttribute('aria-pressed', String(button.dataset.date === date));
      }
      const range = [day.temperature_min_c, day.temperature_max_c].map(degrees).join(' / ');
      const [condition] = conditionFor(day.condition);
      const conditionLabel = Object.hasOwn(WEATHER, day.condition) ? `<span class="small">${condition}</span>` : '';
      detail.innerHTML = `<div class="detail-head"><h3>${longDay.format(new Date(date))}</h3>${conditionLabel}</div>
        <dl class="metrics">
          ${metric('Températures', 'thermometer', range)}
          ${metric('Précipitations', 'weather-rainy', measure(day.precipitations_mm, 'mm'), numeric(day.probabilite_max_pct) === null ? '' : `Risque horaire max. ${format(day.probabilite_max_pct)} %`)}
          ${metric('Rafales', 'weather-windy', measure(day.rafales_max_kmh, 'km/h'), numeric(day.vent_max_kmh) === null ? '' : `Vent max. ${measure(day.vent_max_kmh, 'km/h')}`)}
          ${metric('Ensoleillement', 'weather-sunny', measure(day.ensoleillement_h, 'h'))}
        </dl>`;
    }

    render() {
      if (!this.system || !this.config) return;
      const { states } = this.system;
      const config = this.config;
      const [weather, forecast, rain, updated, radar] = [config.weather_entity, config.forecast_entity, config.rain_entity, config.updated_entity, config.radar_entity].map(id => availableState(states[id]));
      const light = config.theme === 'light' || (config.theme === 'auto' && !this.system.themes?.darkMode);
      const parts = [weather, forecast, rain, updated, radar, light, this.system.config?.time_zone];
      if (this.last && parts.every((piece, index) => this.last[index] === piece)) return;
      this.last = parts;
      this.card.classList.toggle('light', light);
      const focus = this.shadowRoot.activeElement?.dataset;
      this.days = Array.isArray(forecast?.attributes.jours) ? forecast.attributes.jours.filter(day => validDay(day?.date)).slice(0, 7) : [];
      const [condition, weatherIcon] = conditionFor(weather?.state);
      const temp = weather?.attributes.temperature;
      const header = `<header class="head"><div class="brand"><img class="brand-mark" src="/meteo_solaire/icon.png" alt="" width="48" height="48"><div>
        <h2>${escape(config.title)}</h2>${config.location ? `<p class="place">${escape(config.location)}</p>` : ''}</div></div>
        <div class="current" aria-label="Conditions actuelles">${icon(weatherIcon)}<div class="condition"><span class="temperature">${numeric(temp) === null ? '—' : `${format(temp)}${escape(weather.attributes.temperature_unit || '°C')}`}</span><span class="condition-label">${condition}</span></div></div></header>`;
      if (!this.days.length) {
        const info = states[config.forecast_entity] ? 'La carte affichera les données dès le prochain calcul.' : 'Vérifie l’entité de prévision configurée pour la carte.';
        this.content.innerHTML = `${header}<div class="placeholder"><strong>Prévisions indisponibles</strong>${info}</div>`;
        return;
      }
      const [today, tomorrow] = this.days;
      const hasSolar = this.days.some(day => numeric(day.production_kwh) !== null);
      const solar = hasSolar ? `<div class="board">
        <section class="hero" aria-label="Production estimée aujourd’hui"><h3>Solaire prévu aujourd’hui</h3>
          <p class="hero-value">${format(today.production_kwh)} <small>kWh</small></p>
          <p class="hero-next">Demain <strong>${measure(tomorrow?.production_kwh, 'kWh')}</strong></p></section>
        <section aria-label="Prévisions solaires"><div class="chart-head"><h3>Production sur 7 jours</h3>
          <div class="total"><strong>${measure(forecast.state, 'kWh')}</strong></div></div>
          ${this.chart(this.days)}</section></div>` : '';
      this.content.innerHTML = `${header}${solar}${this.weatherWeek(this.days)}
        <section class="detail" id="forecast-detail" aria-live="polite"></section>
        <footer class="foot"><span class="alert">${icon('weather-rainy')}${escape(this.rainStatus(rain, radar))}</span>
          ${updated && this.time(updated.state) ? `<span>Calcul à ${this.time(updated.state)}</span>` : ''}</footer>`;
      this.selectDay(this.days.some(day => day.date === this.selected) ? this.selected : today.date);
      if (validDay(focus?.date) && ['solar', 'weather'].includes(focus.series)) {
        this.content.querySelector(`button[data-series="${focus.series}"][data-date="${focus.date}"]`)?.focus({ preventScroll: true });
      }
    }
  }

  customElements.define(TYPE, MeteoSolaireCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: TYPE, name: 'Météo Solaire', description: 'Production et météo sur sept jours.', preview: true });
})();
