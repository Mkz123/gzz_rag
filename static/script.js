document.addEventListener('DOMContentLoaded', () => {
    // 获取所有需要的DOM元素
    const questionInput = document.getElementById('questionInput');
    const submitBtn = document.getElementById('submitBtn');
    const answerOutput = document.getElementById('answerOutput');
    const contextOutput = document.getElementById('contextOutput');
    const toggleContextBtn = document.getElementById('toggleContext');
    const contextDetails = document.getElementById('contextDetails');
    const contextArrow = toggleContextBtn.querySelector('.arrow');
    const loadingIndicator = document.getElementById('loadingIndicator');
    const ancientScholarVideo = document.getElementById('ancientScholarVideo');

    let audioPlayer = null;

    // --- 视频循环处理器 ---
    // 这个函数将在视频结束时被调用，以实现循环
    const videoLoopHandler = () => {
        ancientScholarVideo.currentTime = 0;
        ancientScholarVideo.play().catch(e => console.error("视频循环播放失败:", e));
    };

    // --- 媒体控制核心逻辑 ---
    const playMedia = (audioBase64) => {
        // 首先确保移除旧的监听器，防止重复添加
        ancientScholarVideo.removeEventListener('ended', videoLoopHandler);

        if (audioBase64) {
            // --- 当有音频时，视频循环播放直到音频结束 ---
            const audioSrc = `data:audio/mp3;base64,${audioBase64}`;
            audioPlayer = new Audio(audioSrc);

            // 1. 启动视频并为其添加循环监听器
            ancientScholarVideo.currentTime = 0;
            ancientScholarVideo.play().catch(e => console.error("视频播放启动失败:", e));
            ancientScholarVideo.addEventListener('ended', videoLoopHandler);

            // 2. 播放音频
            audioPlayer.play().catch(e => console.error("音频播放启动失败:", e));

            // 3. 关键：监听音频结束事件，以停止视频循环
            audioPlayer.addEventListener('ended', () => {
                console.log("音频播放完毕，停止视频循环。");
                ancientScholarVideo.pause();
                ancientScholarVideo.removeEventListener('ended', videoLoopHandler);
            });

        } else {
            // --- 如果没有音频，则只播放视频一次 ---
            console.log("未提供音频，视频将只播放一次。");
            ancientScholarVideo.currentTime = 0;
            ancientScholarVideo.play().catch(e => console.error("视频播放启动失败:", e));
        }
    };

    const stopMedia = () => {
        ancientScholarVideo.pause();
        ancientScholarVideo.removeEventListener('ended', videoLoopHandler);
        if (audioPlayer) {
            audioPlayer.pause();
            audioPlayer = null;
        }
    };
    stopMedia(); // 页面加载时确保媒体是暂停的

    // --- 上下文区域切换 ---
    toggleContextBtn.addEventListener('click', () => {
        const isExpanded = contextDetails.classList.toggle('expanded');
        contextArrow.classList.toggle('expanded', isExpanded);
    });

    // --- 提问逻辑 ---
    const handleQuery = async () => {
        const query = questionInput.value.trim();
        if (!query) return;

        // 1. 设置UI为加载状态，并停止当前所有媒体
        loadingIndicator.classList.add('active');
        submitBtn.disabled = true;
        answerOutput.value = ''; // 清空旧答案
        contextOutput.textContent = '';
        if (contextDetails.classList.contains('expanded')) {
            toggleContextBtn.click();
        }
        stopMedia();

        // 2. 发送API请求
        try {
            const response = await fetch('http://127.0.0.1:5000/query', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: query }),
            });

            // 即使是错误响应，也要先尝试解析JSON体
            const data = await response.json();

            if (!response.ok) {
                // 如果服务器返回了错误状态码（如400, 500），则抛出一个包含错误信息的Error
                throw new Error(data.answer || `服务器错误，状态码: ${response.status}`);
            }

            // 3. 更新UI为成功状态
            answerOutput.value = data.answer || "未能生成回答。";
            contextOutput.textContent = data.context || "无相关上下文信息。";
            
            // 4. 播放媒体 (视频和音频)，新的循环逻辑将在这里生效
            playMedia(data.audio);

        } catch (error) {
            // 5. 更新UI为失败状态，显示明确的错误信息
            console.error('查询失败:', error);
            // 这一步是关键，确保用户能看到错误原因
            answerOutput.value = `请求失败: ${error.message}\n\n请检查：\n1. 后端服务(app.py)是否已启动且无报错。\n2. DashScope API Key 是否配置正确且有额度。\n3. 网络连接是否正常。`;
        } finally {
            // 6. 无论成功失败，都恢复UI
            loadingIndicator.classList.remove('active');
            submitBtn.disabled = false;
        }
    };

    // --- 事件监听 ---
    submitBtn.addEventListener('click', handleQuery);
    questionInput.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            handleQuery();
        }
    });
});