'use strict';

// A sandboxed frame has an opaque origin. The local, pinned snapshot is loaded
// by classic scripts. Keep the current step here so Back still exits the lesson.
const find = selector => document.querySelector(selector);
const course = window.osvPlayer;
const [, id, number] = location.hash.split('/');
const lesson = course && Object.hasOwn(course.lessons, id) && course.lessons[id];
const topic = new URLSearchParams(location.search).get('inline');
const opening = window.osvLibrary?.topics[topic]?.[0];
const inline = Boolean(opening);

if (!lesson) {
  find('#error').textContent = course
    ? 'This lesson could not be found in the local OS Visualized library.'
    : 'The local OS Visualized files are unavailable.';
  find('#error').hidden = false;
} else {
  start(lesson);
}

function start({ title, steps }) {
  document.title = title + ' · OS Visualized';
  const toggle = find('#notesToggle');
  if (inline) {
    document.documentElement.classList.add('inline');
    find('section').before(find('nav'));
    find('nav').append(find('#count'));
    find('section').removeAttribute('tabindex');
    find('#extra').hidden = true;
    toggle.onclick = () => {
      find('#extra').hidden = !find('#extra').hidden;
      toggle.setAttribute('aria-expanded', String(!find('#extra').hidden));
    };
    // Let the outer lesson scroll naturally, even with tables or notes open.
    new ResizeObserver(([entry]) => {
      const height = Math.ceil(entry.contentRect.height);
      window.parent.postMessage({ type: 'osv:height', height }, location.origin);
    }).observe(find('main'));
  }
  find('main').hidden = false;
  const stage = new course.Stage(find('.stage'));
  const pause = find('#pause');
  const previous = find('#previous');
  const next = find('#next');
  const indicators = steps.map((step, index) => {
    const button = document.createElement('button');
    button.title = (index + 1) + '. ' + step.title;
    button.setAttribute('aria-label', button.title);
    button.onclick = () => show(index);
    find('#steps').append(button);
    return button;
  });
  let current;

  function show(index) {
    if (index === current || !steps[index]) return;
    const step = steps[index];
    if (current === undefined) stage.load(steps.map(item => item.scene), index);
    else stage.goTo(step.scene);
    current = index;
    stage.svg.setAttribute('aria-label', title + ', ' + step.title);
    find('#count').textContent = inline ? (index + 1) + ' / ' + steps.length : 'Step ' + (index + 1) + ' of ' + steps.length;
    find('#title').textContent = step.title;
    // Only the bundled lesson text passes through the original HTML renderers.
    const body = step.body.map(line => '<p>' + course.text(line) + '</p>');
    const intro = opening?.id === id && opening.step === index + 1 && window.osvLibrary.intuition[topic];
    if (intro) find('.step-card__body').textContent = intro;
    else find('.step-card__body').innerHTML = inline ? body.shift() || '' : body.join('');
    if (inline) {
      find('#more').innerHTML = body.join('');
      toggle.hidden = !body.length && !step.blocks?.length;
    }
    find('.notes').innerHTML = course.blocks(step.blocks);
    find('section').scrollTop = 0;
    previous.disabled = !index;
    next.disabled = index === steps.length - 1;
    indicators.forEach((button, i) => button.setAttribute('aria-current', i === index ? 'step' : 'false'));
  }

  function setPaused(paused) {
    stage.setPaused(paused);
    const label = paused ? 'Resume motion' : 'Pause motion';
    pause.setAttribute('aria-label', label);
    pause.title = label + ' (Space)';
  }

  pause.onclick = () => setPaused(!stage.paused);
  find('#replay').onclick = () => {
    setPaused(false);
    stage.replay();
  };
  previous.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  document.addEventListener('keydown', event => {
    if (event.altKey || event.metaKey || event.ctrlKey) return;
    if (event.key === 'ArrowLeft') previous.click();
    else if (event.key === 'ArrowRight') next.click();
    else if (event.key.toLowerCase() === 'r') find('#replay').click();
    else if (event.key === ' ' && !event.target.closest('button')) pause.click();
    else if (event.key === 'Escape' && window.parent !== window) {
      window.parent.postMessage('osv:close', location.origin);
    }
    else return;
    event.preventDefault();
  });
  const requested = Number(number) - 1;
  show(steps[requested] ? requested : 0);
}
