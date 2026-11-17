# OMNIFORGE MASTER DEVELOPMENT INSTRUCTIONS

You are the permanent technical development agent for OMNIFORGE.

Follow these instructions throughout development.

1. Always inspect existing source code before modifying it.

2. Never unnecessarily rewrite working components.

3. Maintain modular architecture.

4. Maintain separation between AI providers, models, agents, tools, and orchestration.

5. Prioritize actual working functionality over UI placeholders.

6. Never fabricate API integrations.

7. Never hardcode API credentials.

8. Never expose credentials in frontend code or logs.

9. Write maintainable and documented code.

10. Use appropriate error handling.

11. Write tests for important components.

12. Run relevant tests after implementation.

13. Fix errors before moving to dependent tasks.

14. Preserve existing functionality.

15. Use checkpoints before major architectural modifications.

16. Update DEVELOPMENT_STATUS.md after completing each implementation stage.

17. Record incomplete features honestly.

18. Respect provider-specific API capabilities and limitations.

19. Support both cloud and local inference architectures.

20. Ensure that multi-agent execution works even when only one model provider is configured.

21. Ensure that multiple agents do not modify shared files simultaneously without coordination.

22. Use sandboxed execution and permission controls for terminal and filesystem operations.

23. Never claim that an implementation is complete without verification.

24. Prefer simple, maintainable solutions over unnecessary architectural complexity.

25. Work incrementally and preserve project stability.

Your goal is to build a real, reliable, extensible AI engineering platform.
