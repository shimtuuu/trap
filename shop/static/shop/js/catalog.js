// Живой поиск, фильтрация и сортировка каталога без перезагрузки страницы.
(function () {
    const searchInput = document.getElementById('search-input');
    const categorySelect = document.getElementById('category-select');
    const sortSelect = document.getElementById('sort-select');
    const grid = document.getElementById('catalog-grid');

    if (!searchInput || !grid) {
        return;
    }

    function escapeHtml(value) {
        return String(value)
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;')
            .replaceAll("'", '&#039;');
    }

    function render(products) {
        if (!products.length) {
            grid.innerHTML = '<div class="empty">Ничего не найдено.</div>';
            return;
        }
        grid.innerHTML = products.map(function (p) {
            const highlightClass = p.highlight ? ' low-stock' : '';
            return (
                '<div class="product-card' + highlightClass + '">' +
                '<a href="/product/' + p.id + '/">' +
                '<img src="' + escapeHtml(p.image_url) + '" alt="' + escapeHtml(p.name) + '">' +
                '</a>' +
                '<div class="card-body">' +
                '<div class="producer">' + escapeHtml(p.producer) + '</div>' +
                '<a href="/product/' + p.id + '/" class="card-name">' + escapeHtml(p.name) + '</a>' +
                '<div class="meta">Категория: <span class="value">' + escapeHtml(p.category) + '</span></div>' +
                '<div class="meta">Количество: <span class="value">' + escapeHtml(p.stock_label) + '</span></div>' +
                '<div class="meta">Материал: <span class="value">' + escapeHtml(p.material) + '</span></div>' +
                '<div class="price">' + escapeHtml(p.price) + ' ₽</div>' +
                '</div>' +
                '</div>'
            );
        }).join('');
    }

    let timer = null;

    function load() {
        const params = new URLSearchParams();
        if (searchInput.value.trim()) {
            params.set('q', searchInput.value.trim());
        }
        if (categorySelect.value) {
            params.set('category', categorySelect.value);
        }
        if (sortSelect.value) {
            params.set('sort', sortSelect.value);
        }
        fetch('/api/products/?' + params.toString())
            .then(function (response) { return response.json(); })
            .then(function (data) { render(data.products); })
            .catch(function () {
                grid.innerHTML = '<div class="empty">Не удалось загрузить каталог.</div>';
            });
    }

    function schedule() {
        if (timer) {
            clearTimeout(timer);
        }
        timer = setTimeout(load, 250);
    }

    searchInput.addEventListener('input', schedule);
    categorySelect.addEventListener('change', load);
    sortSelect.addEventListener('change', load);
})();
