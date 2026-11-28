export function mountPagination(results, load) {
    let pending;
    let displayed = new URL(location.href);
    const status = document.createElement("p");
    status.className = "suggest-status";
    status.setAttribute("role", "status");
    results.before(status);

    function collectionKey(url) {
        const query = new URLSearchParams(url.search);
        query.delete("page");
        query.sort();
        return url.pathname + "?" + query;
    }

    async function navigate(url, fromHistory = false) {
        pending?.abort();
        const request = new AbortController();
        pending = request;
        results.setAttribute("aria-busy", "true");
        status.textContent = "";
        try {
            await load(url, request.signal);
            if (request.signal.aborted) return;
            if (!fromHistory && url.href !== location.href) history.pushState(null, "", url);
            displayed = url;
            const info = results.querySelector(".page-info");
            if (info) {
                info.tabIndex = -1;
                info.focus({ preventScroll: true });
            }
        } catch {
            if (request.signal.aborted) return;
            if (fromHistory) {
                location.reload();
                return;
            }
            status.textContent = "Couldn’t load that page. Try again.";
        } finally {
            if (pending === request) {
                pending = undefined;
                results.removeAttribute("aria-busy");
            }
        }
    }

    results.addEventListener("click", event => {
        const link = event.target.closest(".pagination a");
        if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey ||
                event.ctrlKey || event.shiftKey || event.altKey) return;
        const url = new URL(link.href);
        if (url.origin !== location.origin || collectionKey(url) !== collectionKey(displayed)) return;
        event.preventDefault();
        void navigate(url);
    });
    window.addEventListener("popstate", () => {
        const url = new URL(location.href);
        if (url.origin === displayed.origin && collectionKey(url) === collectionKey(displayed)) {
            void navigate(url, true);
        }
    });
}
