<script>
document.addEventListener("DOMContentLoaded", function () {
    const mode = document.getElementById("id_mode_paiement");

    function toggleCredit() {
        document.querySelectorAll(".credit-only").forEach(el => {
            el.style.display = mode.value === "credit" ? "flex" : "none";
        });
    }

    toggleCredit();
    mode.addEventListener("change", toggleCredit);
});
</script>
