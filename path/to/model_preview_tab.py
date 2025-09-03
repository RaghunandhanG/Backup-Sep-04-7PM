import threading

class ModelPreviewTab:
    def __init__(self, parent, app_instance):
        self.preview_thread = None
        self.preview_stop_event = threading.Event()

    def start_preview_process(self):
        """Start the model preview in a background thread (non-blocking)."""
        if getattr(self, "preview_running", False):
            return                                    # Already running

        self.preview_running = True
        self.preview_stop_event.clear()

        # Lock other tabs while preview is active
        if hasattr(self.app, "lock_tabs_for_model_preview"):
            self.app.lock_tabs_for_model_preview()

        def _worker():
            """Heavy preview logic executed in a worker thread."""
            try:
                self._run_preview_logic()             # <-- your original heavy code
            finally:
                # Always clean-up – make UI responsive again
                self.preview_running = False
                if hasattr(self.app, "unlock_all_tabs"):
                    self.app.unlock_all_tabs()

        self.preview_thread = threading.Thread(target=_worker, daemon=True)
        self.preview_thread.start()

    def stop_preview_process(self):
        """Request the preview thread to stop – returns immediately."""
        if not getattr(self, "preview_running", False):
            return

        # Signal worker to stop (your _run_preview_logic should check this flag)
        self.preview_stop_event.set()

        # Wait briefly in another short thread so UI never freezes
        def _wait_for_stop():
            if self.preview_thread and self.preview_thread.is_alive():
                self.preview_thread.join()
            if hasattr(self.app, "unlock_all_tabs"):
                self.app.unlock_all_tabs()

        threading.Thread(target=_wait_for_stop, daemon=True).start()

    def _run_preview_logic(self):
        """
        Moved-out core preview routine.
        Put **all** your existing long-running 'preview' code here,
        but make sure to periodically check `self.preview_stop_event.is_set()`
        and break gracefully when it becomes True.
        """
        # ... heavy original logic ...
        pass 