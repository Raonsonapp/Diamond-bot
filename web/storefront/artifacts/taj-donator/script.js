// Modal logic
const modal = document.getElementById('order-modal');
const closeBtn = document.querySelector('.close');
const packages = document.querySelectorAll('.package');
const modalTitle = document.getElementById('modal-title');
const modalDetails = document.getElementById('modal-details');
const orderForm = document.getElementById('order-form');

let currentOrder = {};

packages.forEach(pkg => {
    pkg.addEventListener('click', () => {
        const card = pkg.closest('.game-card');
        const gameName = card.querySelector('h3').textContent;
        const amount = pkg.dataset.amount;
        const price = pkg.dataset.price;
        const currency = gameName.includes('Telegram') ? 'Stars' : (gameName.includes('PUBG') ? 'UC' : 'Алмаз');

        currentOrder = { game: gameName, amount, price, currency };

        modalTitle.textContent = `Фармоиш: ${gameName}`;
        modalDetails.textContent = `${amount} ${currency} — ${price} сомонӣ`;
        modal.style.display = 'block';
    });
});

closeBtn.addEventListener('click', () => {
    modal.style.display = 'none';
});

window.addEventListener('click', (e) => {
    if (e.target === modal) {
        modal.style.display = 'none';
    }
});

orderForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const gameId = document.getElementById('game-id').value;
    const nickname = document.getElementById('nickname').value;

    alert(`Фармоиш қабул шуд!\\nБози: ${currentOrder.game}\\nМиқдор: ${currentOrder.amount}\\nНарх: ${currentOrder.price} сомонӣ\\nID: ${gameId}\\nНик: ${nickname || 'не дода шуд'}\\n\\nИн демо аст. Дар версияи воқеӣ пардохт сурат мегирад.`);
    modal.style.display = 'none';
    orderForm.reset();
});

// Simple language toggle (placeholder)
function toggleLang() {
    alert('Забон тағйир дода мешавад (дар версияи пурра)');
}

// Smooth scroll
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({ behavior: 'smooth' });
        }
    });
});