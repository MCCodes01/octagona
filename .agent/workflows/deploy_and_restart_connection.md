---
description: Deploy changes to the UFC webapp and reset the connection (port-forward)
---

1. Apply the Kubernetes deployment manifest
   `kubectl apply -f k8s-deployment.yaml`

2. Restart the deployment to pick up changes
   `kubectl rollout restart deployment ufc-webapp -n ufc-webapp`

3. Wait for the new pod to be ready
   `kubectl rollout status deployment/ufc-webapp -n ufc-webapp`

4. Reset the connection (port-forward)
   // turbo
   `pkill -f "kubectl port-forward" || true`
   
   `kubectl port-forward -n ufc-webapp service/ufc-webapp 9090:8080 > /dev/null 2>&1 &`

5. Verify connection
   `curl -s -o /dev/null -w "%{http_code}" http://localhost:9090/events/`
