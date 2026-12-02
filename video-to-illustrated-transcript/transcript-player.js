const player = document.getElementById('player');
const playing = document.getElementById('playing');
let stopAt = null;
let pendingPlay = 0;
document.getElementById('q').addEventListener('input', (event) => {
    const q = event.currentTarget.value.trim().toLowerCase();
    for (const article of document.querySelectorAll('article')) {
        article.hidden = !article.textContent.toLowerCase().includes(q);
    }
});
for (const button of document.querySelectorAll('button[data-start]')) {
    button.addEventListener('click', async () => {
        const request = ++pendingPlay;
        if (player.readyState === 0) {
            await new Promise(resolve => player.addEventListener('loadedmetadata', resolve, {once: true}));
        }
        if (request !== pendingPlay) return;
        stopAt = Number(button.dataset.end);
        player.currentTime = Number(button.dataset.start);
        playing.textContent = button.closest('article').querySelector('time').textContent;
        try {
            await player.play();
        } catch {
            playing.textContent = 'پخش صدا ممکن نشد.';
        }
    });
}
player.addEventListener('timeupdate', () => {
    if (stopAt !== null && player.currentTime >= stopAt) {
        stopAt = null;
        player.pause();
    }
});
