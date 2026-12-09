# Example: an app tutorial

A four-step how-to filmed in an app with Maestro. Swap in your app's IDs and deep links.

1. Seed a test account with believable data (made-up names, no test words on screen).
2. Record the take:
   ```bash
   APP_ID=com.example.app MAESTRO_ENV="-e PHONE=5550100 -e CODE=123456 -e TRIP=abc" \
     ../../recorders/ios-sim-take.sh flows/add-stop.yaml raw/add-stop.mp4
   ```
3. Look at it frame by frame: `vgen sheet raw/add-stop.mp4 1`.
4. Put the right times in `tutorial.yaml`'s clips, then `vgen build tutorial.yaml`.

`flows/shared/` holds steps every take uses, such as signing in.
