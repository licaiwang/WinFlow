document.addEventListener('DOMContentLoaded', function () {

    // 1. 初始化 Mermaid
    mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'loose',
        theme: 'base',
        flowchart: { curve: 'basis' }
    });

    // 2. 當 Mermaid 渲染完成後，綁定縮放功能
    mermaid.run({
        querySelector: '.mermaid',
        postRenderCallback: (id) => {
            const svgElement = document.querySelector(`#${id}`);
            panZoomInstance = svgPanZoom(svgElement, {
                zoomEnabled: true,
                controlIconsEnabled: true,
                fit: true,
                center: true,
                minZoom: 0.1,
                maxZoom: 10
            });
        }
    });

    // 3. 點擊節點觸發彈窗 (由 Python 生成的 click 事件呼叫)
    window.showStageDetail = function (nodeId) {
        // Parse the JSON data from the script tag defined in the HTML
        const stageList = JSON.parse(document.getElementById('stage-data').textContent);
        const stageData = stageList.find(s => s.uuid_clean === nodeId);

        if (stageData) {
            document.getElementById('modalNodeName').innerText = stageData.name;
            document.getElementById('modalStatus').innerText = stageData.status;
            document.getElementById('modalTime').innerText = stageData.last_response;
            document.getElementById('modalPurpose').innerText = stageData.purpose;
            document.getElementById('modalInput').innerText = JSON.stringify(stageData.input, null, 2);

            // 顯示 Modal
            const myModal = new bootstrap.Modal(document.getElementById('nodeModal'));
            myModal.show();
        }
    };

    function resetZoom() {
        if (panZoomInstance) {
            panZoomInstance.reset();
            panZoomInstance.center();
        }
    }
});
