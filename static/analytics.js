const list = document.getElementById('links');
const status = document.getElementById('status');
const empty = document.getElementById('empty');
const refresh = document.getElementById('refresh');

async function request(path, options = {}) {
  const response = await fetch(path, { cache: 'no-store', ...options });
  if (!response.ok) {
    if (response.status === 404) throw new Error('This link no longer exists. Refresh the list.');
    if (response.status === 409) throw new Error('This short code is already taken. Please choose another.');
    if (response.status === 422) throw new Error('Enter a valid HTTP or HTTPS URL and a non-reserved code of 1–64 letters, numbers, hyphens, or underscores.');
    throw new Error('Unable to complete the request. Please try again.');
  }
  return response.status === 204 ? null : response.json();
}

function renderLink(link, index) {
  const item = document.createElement('li');
  item.className = 'panel';
  item.dataset.id = link.id;
  const heading = document.createElement('div');
  heading.className = 'link-heading';
  const title = document.createElement('h2');
  const shortLink = document.createElement('a');
  shortLink.href = '/' + encodeURIComponent(link.code);
  shortLink.textContent = '/' + link.code;
  title.append((index + 1) + '. ', shortLink);
  const clicks = document.createElement('span');
  clicks.className = 'clicks';
  clicks.textContent = link.clicks + (link.clicks === 1 ? ' click' : ' clicks');
  heading.append(title, clicks);
  const destination = document.createElement('a');
  destination.className = 'destination';
  destination.href = link.url;
  destination.textContent = link.url;
  const actions = document.createElement('div');
  actions.className = 'actions';
  const edit = document.createElement('button');
  edit.type = 'button';
  edit.textContent = 'Edit';
  const remove = document.createElement('button');
  remove.type = 'button';
  remove.className = 'secondary';
  remove.textContent = 'Delete';
  actions.append(edit, remove);
  const form = document.getElementById('edit-template').content.firstElementChild.cloneNode(true);
  const urlInput = form.elements.url;
  const codeInput = form.elements.code;
  urlInput.id = 'url-' + link.id;
  codeInput.id = 'code-' + link.id;
  form.querySelectorAll('label')[0].htmlFor = urlInput.id;
  form.querySelectorAll('label')[1].htmlFor = codeInput.id;
  form.hidden = true;
  edit.addEventListener('click', () => {
    urlInput.value = link.url;
    codeInput.value = link.code;
    form.hidden = false;
    actions.hidden = true;
    urlInput.focus();
  });
  form.querySelector('[data-cancel]').addEventListener('click', () => {
    form.hidden = true;
    actions.hidden = false;
    edit.focus();
  });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const save = form.querySelector('[type=submit]');
    save.disabled = true;
    status.textContent = '';
    try {
      await request('/analytics/links/' + link.id, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: urlInput.value, code: codeInput.value })
      });
      await loadLinks();
      status.textContent = 'Link saved. Click count preserved.';
    } catch (error) {
      status.textContent = error.message;
    } finally {
      save.disabled = false;
    }
  });
  remove.addEventListener('click', async () => {
    if (!confirm('Delete /' + link.code + '? This cannot be undone.')) return;
    remove.disabled = true;
    status.textContent = '';
    try {
      await request('/analytics/links/' + link.id, { method: 'DELETE' });
      await loadLinks();
      status.textContent = 'Link deleted. Its short code is available again.';
    } catch (error) {
      status.textContent = error.message;
    } finally {
      remove.disabled = false;
    }
  });
  item.append(heading, destination, actions, form);
  return item;
}

async function loadLinks() {
  refresh.disabled = true;
  list.setAttribute('aria-busy', 'true');
  try {
    const links = await request('/analytics/links');
    list.replaceChildren(...links.map(renderLink));
    empty.hidden = links.length !== 0;
  } finally {
    refresh.disabled = false;
    list.setAttribute('aria-busy', 'false');
  }
}

async function refreshLinks() {
  status.textContent = 'Loading links…';
  try {
    await loadLinks();
    status.textContent = '';
  } catch (error) {
    status.textContent = error.message;
  }
}
refresh.addEventListener('click', refreshLinks);
refreshLinks();
