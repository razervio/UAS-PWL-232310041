// static/Script.js

let cachedReviews = [];
let currentFilter = 'ALL';

// 1. Memuat nama obat saat aplikasi pertama kali dibuka
document.addEventListener("DOMContentLoaded", function() {
    const drugSelect = document.getElementById('drugSelect');
    
    fetch('/api/get_drugs')
        .then(response => response.json())
        .then(drugs => {
            drugSelect.innerHTML = '<option value="" disabled selected>-- Pilih Obat --</option>';
            drugs.forEach(drug => {
                const opt = document.createElement('option');
                opt.value = drug;
                opt.textContent = drug;
                drugSelect.appendChild(opt);
            });
        })
        .catch(err => {
            console.error("Gagal memuat daftar obat:", err);
            drugSelect.innerHTML = '<option value="" disabled selected>Gagal memuat data obat</option>';
        });
});

//menampilkan tabel buat cek filter yang aktif
function renderTableData(filterClass) {
    const tbody = document.getElementById('reviewTableBody');
    tbody.innerHTML = '';

    // bagi ulasan 
    const filteredReviews = cachedReviews.filter(item => {
        if (filterClass === 'ALL') return true;
        return item.sentiment.toUpperCase() === filterClass;
    });

    if (filteredReviews.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="p-8 text-center text-slate-400 italic">
                    Tidak ada data responden untuk kelas sentimen ini.
                </td>
            </tr>
        `;
        return;
    }

    // masulkin data ke html
    filteredReviews.forEach(item => {
        let badgeStyle = '';
        if (item.sentiment.toUpperCase() === 'POSITIVE') {
            badgeStyle = 'bg-green-50 text-green-700 border-green-200';
        } else if (item.sentiment.toUpperCase() === 'NEGATIVE') {
            badgeStyle = 'bg-red-50 text-red-700 border-red-200';
        } else {
            badgeStyle = 'bg-amber-50 text-amber-700 border-amber-200';
        }

        tbody.insertAdjacentHTML('beforeend', `
            <tr class="hover:bg-slate-50 transition-colors">
                <td class="p-4 font-semibold text-slate-600">${item.review_id}</td>
                <td class="p-4 text-slate-700 font-medium">${item.manufacturer}</td>
                <td class="p-4 text-slate-600 leading-relaxed">${item.review_text}</td>
                <td class="p-4 text-center font-bold text-amber-600">${item.rating} / 5</td>
                <td class="p-4 text-center">
                    <span class="px-2.5 py-1 text-xs font-bold rounded border ${badgeStyle}">
                        ${item.sentiment}
                    </span>
                </td>
            </tr>
        `);
    });
}

//aksi dropdown buat munculin opsi obat yang ada
document.getElementById('drugSelect').addEventListener('change', function() {
    const selectedDrug = this.value;
    if (!selectedDrug) return;

    fetch('/api/get_drug_details', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ drug: selectedDrug })
    })
    .then(res => res.json())
    .then(data => {
        cachedReviews = data.reviews;

        // Reset filter ke keadaan awal (SEMUA)
        currentFilter = 'ALL';
        resetFilterButtons();

        // Munculkan filter kelas dan tabel hasil dashboard secara bersamaan
        document.getElementById('sentimentFilterContainer').classList.remove('hidden');
        document.getElementById('tableDrugName').innerText = selectedDrug;
        document.getElementById('resultsContainer').classList.remove('hidden');

        // Tampilkan datanya langsung ke tabel
        renderTableData('ALL');
    })
    .catch(err => console.error("Gagal memuat detail obat:", err));
});

// 3. Logic Filter Button Klik (Positif, Netral, Negatif)
document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        if (cachedReviews.length === 0) return;

        currentFilter = this.getAttribute('data-filter');
        resetFilterButtons();

        // Ubah tampilan tombol yang aktif agar stand-out
        this.classList.remove('bg-slate-50', 'text-slate-600', 'border-slate-200');
        if (currentFilter === 'ALL') {
            this.className = "filter-btn py-2.5 px-4 text-xs font-bold rounded-xl border border-blue-200 bg-blue-600 text-white transition-all shadow-sm";
        } else if (currentFilter === 'POSITIVE') {
            this.className = "filter-btn py-2.5 px-4 text-xs font-bold rounded-xl border border-green-200 bg-green-600 text-white transition-all shadow-sm";
        } else if (currentFilter === 'NEUTRAL') {
            this.className = "filter-btn py-2.5 px-4 text-xs font-bold rounded-xl border border-amber-200 bg-amber-600 text-white transition-all shadow-sm";
        } else if (currentFilter === 'NEGATIVE') {
            this.className = "filter-btn py-2.5 px-4 text-xs font-bold rounded-xl border border-red-200 bg-red-600 text-white transition-all shadow-sm";
        }

        // Jalankan fungsi filter tabel
        renderTableData(currentFilter);
    });
});

// Mengembalikan style hover default tombol filter kelas
function resetFilterButtons() {
    document.querySelectorAll('.filter-btn').forEach(b => {
        b.className = "filter-btn py-2.5 px-4 text-xs font-bold rounded-xl border border-slate-200 bg-slate-50 text-slate-600 transition-all";
        const fType = b.getAttribute('data-filter');
        if (fType === 'POSITIVE') b.classList.add('hover:bg-green-50', 'hover:text-green-700', 'hover:border-green-200');
        if (fType === 'NEUTRAL') b.classList.add('hover:bg-amber-50', 'hover:text-amber-700', 'hover:border-amber-200');
        if (fType === 'NEGATIVE') b.classList.add('hover:bg-red-50', 'hover:text-red-700', 'hover:border-red-200');
    });
}